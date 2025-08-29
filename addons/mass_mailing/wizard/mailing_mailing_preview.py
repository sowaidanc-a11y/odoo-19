# Part of Odoo. See LICENSE file for full copyright and licensing details.

from markupsafe import Markup

from odoo import api, fields, models
from odoo.tools.misc import file_open


class MailingMailingPreview(models.TransientModel):
    _name = 'mailing.mailing.preview'
    _description = 'Mailing Preview Wizard'

    def _get_model_selection(self):
        result = self.env["ir.model"].sudo().search([("transient", "=", False)])
        return [(model.model, model.name) for model in result]

    mass_mailing_id = fields.Many2one('mailing.mailing', string='Mailing', required=True, ondelete='cascade')
    email_from = fields.Char(string='From', related='mass_mailing_id.email_from')
    subject = fields.Char(string='Subject', compute='_compute_subject')
    body_html = fields.Html(string='Preview Body', compute='_compute_body_preview', sanitize='email_outgoing')
    preview_for = fields.Reference(string='Preview for', selection=_get_model_selection, compute='_compute_test_recipient_ref')

    @api.depends('preview_for')
    def _compute_subject(self):
        for record in self:
            mailing = record.mass_mailing_id
            if not record.preview_for:
                record.subject = mailing.subject or ""
                continue
            record.subject = mailing._render_field(
                'subject', record.preview_for.ids, compute_lang=False
            )[record.preview_for.id]

    @api.depends('mass_mailing_id.mailing_model_real')
    def _compute_test_recipient_ref(self):
        for record in self:
            model = record.mass_mailing_id.mailing_model_real
            res = self.env[model].search([], limit=1)
            record.preview_for = f'{model},{res.id}' if res else False

    @api.depends('preview_for')
    def _compute_body_preview(self):
        with file_open('mass_mailing/static/src/scss/mass_mailing_mail.scss', 'r') as file:
            styles = file.read()
        for record in self:
            mailing = record.mass_mailing_id
            if not record.preview_for:
                record.body_html = mailing.body_html
                continue

            body_html = mailing._render_field(
                'body_html',
                record.preview_for.ids,
                compute_lang=False,
                options={'preserve_comments': True},
            )[record.preview_for.id]
            record.body_html = self.env['ir.qweb']._render('mass_mailing.mass_mailing_mail_layout', {
                'body': body_html,
                'mailing_style': Markup('<style>%s</style>') % styles,
            }, minimal_qcontext=True)
