# Part of Odoo. See LICENSE file for full copyright and licensing details.

import logging
import requests
import time
import uuid

from datetime import timedelta

from odoo import models, fields, _
from odoo.exceptions import UserError, ValidationError, ValidationError
from odoo.http import Stream, request
from odoo.osv import expression
from odoo.tools import ormcache, config

from .res_config_settings import DEFAULT_CLOUD_STORAGE_MIN_FILE_SIZE

_logger = logging.getLogger(__name__)


class CloudStorageAttachment(models.Model):
    _inherit = 'ir.attachment'
    _cloud_storage_upload_url_time_to_expiry = 300  # 300 seconds
    _cloud_storage_download_url_time_to_expiry = 300  # 300 seconds

    type = fields.Selection(
        selection_add=[('cloud_storage', 'Cloud Storage')],
        ondelete={'cloud_storage': 'set url'}
    )

    def _to_http_stream(self):
        if (self.type == 'cloud_storage' and
              self.env['res.config.settings']._get_cloud_storage_configuration()):
            self.ensure_one()
            info = self._generate_cloud_storage_download_info()
            stream = Stream(type='url', url=info['url'])
            if 'time_to_expiry' in info:
                # cache the redirection until 10 seconds before the expiry
                stream.max_age = max(info['time_to_expiry'] - 10, 0)
            return stream
        return super()._to_http_stream()

    def _post_add_create(self, **kwargs):
        super()._post_add_create(**kwargs)
        if kwargs.get('cloud_storage'):
            if not self.env['ir.config_parameter'].sudo().get_param('cloud_storage_provider'):
                raise UserError(_('Cloud Storage is not enabled'))
            for record in self:
                record.write({
                    'raw': False,
                    'type': 'cloud_storage',
                    'url': record._generate_cloud_storage_url(),
                })

    def _migrate_remote_to_local(self):
        if self.type != 'cloud_storage':
            return super()._migrate_remote_to_local()
        url = self._generate_cloud_storage_download_info()['url']
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        if response.status_code != 200:
            raise ValidationError(_(
                "Failed to download attachment (%(id)s) from cloud: %(code)s - %(reason)s",
                id=self.id, code=response.status_code, reason=response.reason,
            ))
        attachment_data = response.content
        _logger.info("Migrating attachment (%s) with url (%s) from cloud_storage to binary.", self.id, self.url)
        self.write({
            'type': 'binary',
            'url': False,
            'raw': attachment_data,
        })

    def _generate_cloud_storage_blob_name(self):
        """
        Generate a unique blob name for the attachment
        :param attachment: an ir.attachment record
        :return: A unique blob name str
        """
        return f'{self.id}/{uuid.uuid4()}/{self.name}'

    # Implement the following methods for each cloud storage provider.
    def _generate_cloud_storage_url(self):
        """
        Generate a cloud blob url without signature or token for the attachment.
        This url is only used to identify the cloud blob.
        :param attachment: an ir.attachment record
        :return: A cloud blob url str
        """
        raise NotImplementedError()

    def _generate_cloud_storage_download_info(self):
        """
        Generate the download info for the public client to directly download
        the attachment's blob from the cloud storage.
        :param attachment: an ir.attachment record
        :return: An download_info dictionary containing:
            * download_url: cloud storage url with permission to download the file
            * time_to_expiry: the time in seconds before the download url expires
        """
        raise NotImplementedError()

    def _generate_cloud_storage_upload_info(self):
        """
        Generate the upload info for the public client to directly upload a
        file to the cloud storage.
        :param attachment: an ir.attachment record
        :return: An upload_info dictionary containing:
            * upload_url: cloud storage url with permission to upload the file
            * method: the request method used to upload the file
            * response_status: the status of the response for a successful
                upload request
            * [Optionally] headers: a dictionary of headers to be added to the
                upload request
        """
        raise NotImplementedError()

    @ormcache()
    def _get_cloud_storage_unsupported_models(self):
        # Some models may use their attachments' data in the business code
        # We should avoid those attachments to be uploaded to the cloud storage
        models = self.env.registry.descendants(['mail.thread.main.attachment'], '_inherit', '_inherits')
        if 'documents.mixin' in self.env:
            models.update(self.env.registry.descendants(['documents.mixin'], '_inherit'))
            models.add('documents.document')
        return list(models)

    def _cron_migrate_local_to_cloud_storage(self):
        """
        A cron job designed to be manually triggered from UI

        The Http server only reschedules the cron job asap without migrating any attachment.
        The cron server will continue the migrating process stopped at the last time by using
        ``cloud_storage_migrate_min_attachment_id``
        """
        if not self.env['ir.config_parameter'].sudo().get_param('cloud_storage_provider'):
            return

        progress = self.env['ir.cron.progress'].sudo().browse(self.env.context.get('ir_cron_progress_id'))
        if not progress:
            return

        # reset the timeout counter which is safe because 1 attachment is at most tried to be uploaded once even if it
        # causes timeout
        progress.timed_out_counter = 0

        def reschedule_asap():
            now = self.env.cr.now().replace(microsecond=0)
            self.env.cr.execute("""
                INSERT INTO ir_cron_trigger(call_at, cron_id)
                VALUES (%s, %s)
            """, [now, progress.cron_id.id])
            self.env.cr.commit()

        def update_min_attachment_id(attachment_id):
            # directly write data of ir_config_parameter to avoid invalidating ormcache
            self.env.cr.execute("UPDATE ir_config_parameter SET value = %s WHERE key = 'cloud_storage_migrate_min_attachment_id'", (str(attachment_id),))
            self.env.cr.commit()

        # directly read data of ir_config_parameter to avoid invalidating ormcache
        self.env.cr.execute("SELECT value FROM ir_config_parameter WHERE key = 'cloud_storage_migrate_min_attachment_id'")
        if not self.env.cr.rowcount:
            self.env.cr.execute("INSERT INTO ir_config_parameter (key, value) VALUES ('cloud_storage_migrate_min_attachment_id', 0)")
            last_attachment_id = 0
        else:
            last_attachment_id = int(self.env.cr.fetchone()[0])

        if request:
            # Don't upload in HTTP server, if the method is called by ``Manually Run`` button from web client
            # The cron job should be rescheduled asap in cron server
            reschedule_asap()
            return

        limit_time_real = config['limit_time_real']
        # ``config['limit_time_real_cron'] == 0`` means unlimited time for cron worker,
        # but will fallback to ``config['limit_time_real']`` for cron thread
        # here we use ``config['limit_time_real']`` for simplicity
        if config['limit_time_real_cron'] and config['limit_time_real_cron'] > 0:
            limit_time_real = config['limit_time_real_cron']
        # use half of the time limit to mitigate the timeout problem
        end_time = limit_time_real // 2 + time.monotonic()

        Documents = self.env.get('documents.document')
        if Documents:
            Documents = Documents.sudo().with_context(active_test=False)

        session = requests.Session()

        for i in range(100):
            attachment = self.sudo().search(
                expression.AND([
                    [
                        ('id', '>', last_attachment_id),
                        # ignore attachments uploaded recently in case their binaries are unfortunately used by business
                        # codes which may block important business operations
                        ('create_date', '<', fields.Datetime.now() - timedelta(days=90)),
                    ],
                    self._get_domain_to_upload_to_cloud_storage(),
                ]),
                limit=1,
                order='id asc'
            )

            last_attachment_id = attachment.id

            if not attachment:
                # all attachments have been processed
                update_min_attachment_id(attachment.search([], limit=1, order='id desc').id)
                return

            if not i:
                # reschedule the cron job asap in case the process is killed because of timeout
                reschedule_asap()

            # commit progress before upload to upload file only once even if it timeout
            update_min_attachment_id(attachment.id)

            if Documents and Documents.search_count([('attachment_id', '=', attachment.id)]):
                # skip the attachment if it is also used by documents
                continue
            
            if not attachment.store_fname:
                continue

            try:
                attachment._migrate_local_to_cloud_storage(session)
                self.env.cr.commit()
                _logger.info('uploaded attachment %s to cloud storage', attachment.id)
            except Exception as e:  # noqa: BLE001
                _logger.warning('Failed to upload attachment %s to cloud storage: %s', attachment.id, e)
                # in case the records is modified by another transaction concurrently
                self.env.invalidate_all(flush=False)
                self.env.cr.rollback()

            if end_time < time.monotonic():
                break

    @ormcache()
    def _get_domain_to_upload_to_cloud_storage(self):
        registry = self.env.registry
        MailThread = registry['mail.thread']
        unsupported_models = set(self._get_cloud_storage_unsupported_models())
        # get models may have the chatter in the form view
        model_names = [
            model_name for model_name, model_class in registry.items()
            if issubclass(model_class, MailThread)
            and not model_class._abstract
            and not model_class._transient
            and model_name not in unsupported_models
        ]
        model_names = [m[0] for m in self.env['ir.ui.view']._read_group(
            [('model', 'in', model_names), ('type', '=', 'form')], groupby=['model'])]
        if 'discuss.channel' not in model_names:
            model_names.append('discuss.channel')
        domain = (
            # ignore if attachment is already a cloud storage attachment
            ('type', '=', 'binary'),
            # ignore if attachment has url
            ('url', '=', False),
            # ignore if attachment is too small
            ('file_size', '>', int(self.env['ir.config_parameter'].sudo().get_param('cloud_storage_min_file_size', DEFAULT_CLOUD_STORAGE_MIN_FILE_SIZE))),
            # ignore if attachment is not supported by cloud storage
            ('res_model', 'in', model_names),
            # ignore if attachment doesn't have a record
            ('res_id', '!=', False),
            # ignore if attachment is for a field
            ('res_field', '=', False),
        )
        return domain

    def _migrate_local_to_cloud_storage(self, session):
        if self.type != 'binary':
            raise ValidationError(_("Attachment (%s) is not a binary attachment and cannot be migrated to cloud storage.", self.id))
        if not self.store_fname:
            raise ValidationError(_("Attachment (%s) does not have a stored filename and cannot be migrated to cloud storage.", self.id))
        filepath = self._full_path(self.store_fname)
        self.url = self._generate_cloud_storage_url()
        upload_info = self._generate_cloud_storage_upload_info()
        headers = upload_info.get('headers')
        with open(filepath, 'rb') as f:
            # upload rate limit can be set by nginx proxy for
            # google cloud storage or azure blob storage by url matching
            response = session.request(upload_info['method'], upload_info['url'], data=f, headers=headers, timeout=10)
            if response.status_code != upload_info['response_status']:
                raise ValidationError(f'Failed to upload attachment {self.id} to cloud storage: {response.status_code}')
        self.write({
            'type': 'cloud_storage',
            'raw': False,
        })
