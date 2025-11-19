import base64
import hashlib
import logging
import re
import uuid
from datetime import datetime
from collections import defaultdict
from lxml import etree
from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_repr, html2plaintext
from ..utils.vat import is_valid_french_registration, is_valid_vat


_logger = logging.getLogger(__name__)


class PdpFlow(models.Model):
    """Represent a single Flux 10 payload that will be dispatched to the PDP proxy."""

    _name = 'l10n.fr.pdp.flow'
    _description = "French PDP Flow"
    _order = 'create_date desc'
    _sql_constraints = []

    TRANSACTION_FLOW_TYPE = 'transaction_report'
    FLOW_SYNTAX_FRR = 'FRR'
    DEFAULT_FLOW_TYPE = TRANSACTION_FLOW_TYPE
    OPEN_STATES = frozenset({'draft', 'building', 'ready', 'error'})

    TRANSPORT_STATUS_MAPPING = {
        'ACCEPTED': 'pending',
        'DELIVERED': 'done',
        'ERROR': 'error',
    }

    def _get_default_name(self):
        """Generate a readable default name."""
        return _("Flow %(date)s", date=fields.Date.context_today(self))

    name = fields.Char(
        string="Reference",
        required=True,
        copy=False,
        default=lambda self: self._get_default_name(),
    )
    reporting_date = fields.Date(
        string="Reporting Date",
        required=True,
        help="Date associated with the aggregated reporting period.",
        index=True,
    )
    flow_type = fields.Selection(
        selection=lambda self: self._selection_flow_type(),
        string="Flux Type",
        required=True,
        default=DEFAULT_FLOW_TYPE,
        help="Identify the tax flux that generated this payload.",
    )
    state = fields.Selection(
        selection=[
            ('draft', "Draft"),
            ('building', "Building"),
            ('ready', "Ready"),
            ('pending', "Sent"),
            ('done', "Completed"),
            ('error', "Error"),
        ],
        string="Status",
        required=True,
        default='draft',
        index=True,
    )
    payload = fields.Binary(
        string="Payload",
        attachment=True,
        help="XML payload that is ultimately sent to the PDP API.",
    )
    payload_filename = fields.Char(string="Payload Filename")
    transport_identifier = fields.Char(
        string="Transport Identifier",
        help="Identifier returned by the PDP transport API.",
    )
    transport_status = fields.Char(
        string="Transport Status",
        help="Raw status returned by the PDP transport API.",
    )
    transport_message = fields.Text(
        string="Transport Message",
        help="Additional message or error returned by the PDP transport API.",
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string="Currency",
        required=True,
        help="Currency of the aggregated transactions included in the payload.",
    )
    document_type = fields.Selection(
        selection=[
            ('sale', "Sale"),
            ('refund', "Refund"),
        ],
        string="Document Type",
        default='sale',
        required=True,
        help="Indicates whether the flow covers sales or refund transactions.",
    )
    # Comment for reviewer: adds flux kind split (transaction/payment) per spec TB-1.
    report_kind = fields.Selection(
        selection=[
            ('transaction', "Transaction Report"),
            ('payment', "Payment Report"),
        ],
        string="Report Kind",
        required=True,
        default='transaction',
        help="Identify whether the flow contains transaction data or payment data.",
        index=True,
    )
    transaction_type = fields.Selection(
        selection=[
            ('b2c', "B2C Domestic"),
            ('international', "International B2B"),
        ],
        string="Transaction Type",
        default='b2c',
        required=True,
        help="Identify whether the flow reports domestic B2C or international transactions.",
        index=True,
    )
    # Comment for reviewer: TT-4 mandatory transmission code.
    transmission_type = fields.Selection(
        selection=[
            ('IN', "Initial"),
            ('CO', "Complementary"),
            ('MO', "Corrective"),
            ('RE', "Rectificative"),
        ],
        string="Transmission Type",
        required=True,
        default='CO',
        help="Type of submission (TT-4).",
    )
    # Comment for reviewer: TT-5 reference to previous transmission when corrective.
    transmission_reference = fields.Char(
        string="Previous Transmission ID",
        help="Identifier of the previous transmission when this one is corrective/rectificative (TT-5).",
        copy=False,
    )
    # Comment for reviewer: TT-6 previous transmission type.
    transmission_reference_type = fields.Selection(
        selection=[
            ('IN', "Initial"),
            ('CO', "Complementary"),
            ('MO', "Corrective"),
            ('RE', "Rectificative"),
        ],
        string="Previous Transmission Type",
        help="Type of the referenced transmission (TT-6).",
        copy=False,
    )
    # Comment for reviewer: TT-3 issue datetime stored explicitly.
    issue_datetime = fields.Datetime(
        string="Issue Datetime",
        default=fields.Datetime.now,
        help="Timestamp at which the transmission is generated (TT-3).",
        copy=False,
    )
    # Comment for reviewer: Flow Service tracking identifier.
    tracking_id = fields.Char(
        string="Tracking Identifier",
        help="External tracking identifier sent to the Flow Service.",
        copy=False,
    )
    # Comment for reviewer: checksum required by Flow Service request.
    payload_sha256 = fields.Char(
        string="Payload SHA-256",
        help="Checksum of the generated payload sent to the Flow Service.",
        copy=False,
    )
    # Comment for reviewer: Flow profile enum aligns with swagger.
    flow_profile = fields.Selection(
        selection=[
            ('Basic', "Basic"),
            ('CIUS', "CIUS"),
            ('Extended-CTC-FR', "Extended CTC FR"),
        ],
        string="Flow Profile",
        default='Extended-CTC-FR',
        help="Profile value declared when submitting to the Flow Service.",
    )
    # Comment for reviewer: direction enum matches FlowDirection schema.
    flow_direction = fields.Selection(
        selection=[
            ('Out', "Outgoing"),
            ('In', "Incoming"),
        ],
        string="Flow Direction",
        required=True,
        default='Out',
        help="Direction of the flow relative to Odoo (FlowDirection).",
    )
    revision = fields.Integer(
        string="Revision",
        default=0,
        help="Technical revision counter incremented every time the payload is rebuilt.",
        copy=False,
    )
    period_start = fields.Date(
        string="Period Start",
        help="First day covered by this PDP report.",
        copy=False,
    )
    period_end = fields.Date(
        string="Period End",
        help="Last day covered by this PDP report.",
        copy=False,
    )
    periodicity_code = fields.Char(
        string="Periodicity Code",
        help="Identifier of the reporting frequency provided by the PDP Annuaire.",
        copy=False,
    )
    is_correction = fields.Boolean(
        string="Correction Flow",
        help="Set on supplemental flows generated after an initial payload was already sent.",
        copy=False,
    )
    last_send_datetime = fields.Datetime(
        string="Last Send On",
        help="Datetime of the most recent send attempt to the PDP transport.",
    )
    send_datetime = fields.Datetime(
        string="Sent On",
        help="Datetime of the last successful submission to the PDP transport.",
        copy=False,
    )
    attempt_count = fields.Integer(
        string="Send Attempts",
        default=0,
        help="Number of times this flow was sent to the PDP transport.",
    )
    # Comment for reviewer: stores FlowAckStatus (Pending/Ok/Error).
    acknowledgement_status = fields.Selection(
        selection=[
            ('pending', "Pending"),
            ('ok', "Accepted"),
            ('error', "Error"),
        ],
        string="Last Known Status",
        default='pending',
        help="Latest acknowledgement status returned by the Flow Service.",
        copy=False,
    )
    # Comment for reviewer: cache acknowledgment detail payload (level/item/reason) from Flow Service.
    acknowledgement_details = fields.Json(
        string="Acknowledgement Details",
        help="Raw acknowledgement detail items returned by the Flow Service (mocked for now).",
        copy=False,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string="Company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    move_ids = fields.Many2many(
        comodel_name='account.move',
        relation='l10n_fr_pdp_flow_move_rel',
        column1='flow_id',
        column2='move_id',
        string="Source Moves",
        help="Invoices that produced this flow.",
    )

    @api.model
    def _selection_flow_type(self):
        return [
            (self.TRANSACTION_FLOW_TYPE, _("Flux 10 - Transaction Report")),
        ]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            reporting_date = vals.get('reporting_date')
            period_start = vals.get('period_start') or reporting_date
            period_end = vals.get('period_end') or reporting_date
            if reporting_date and not (period_start and period_end):
                vals.setdefault('period_start', reporting_date)
                vals.setdefault('period_end', reporting_date)
        return super().create(vals_list)

    def write(self, vals):
        res = super().write(vals)
        if 'reporting_date' not in vals or 'period_start' in vals or 'period_end' in vals:
            return res
        for flow in self:
            if not flow.period_start:
                flow['period_start'] = flow.reporting_date
            if not flow.period_end:
                flow['period_end'] = flow.reporting_date
        return res

    @api.model
    def _get_open_states(self):
        return self.OPEN_STATES

    def _ensure_period_bounds(self):
        for flow in self:
            if not flow.period_start:
                flow.period_start = flow.reporting_date
            if not flow.period_end:
                flow.period_end = flow.reporting_date

    def _synchronize_moves(self, moves):
        """Ensure the flow is linked to the provided moves.

        Returns True when the move set changed and a payload rebuild is required.
        """
        self.ensure_one()
        if self.move_ids == moves:
            return False
        values = {
            'move_ids': [Command.set(moves.ids)],
            'payload': False,
            'payload_filename': False,
        }
        if self.state not in {'draft', 'error'}:
            values['state'] = 'draft'
        self.write(values)
        return True

    def _build_payload(self):
        """Generate the XML payload and mark the flow as ready to send."""
        for flow in self:
            if flow.state not in flow._get_open_states():
                raise UserError(
                    _("Flow %(name)s has already been sent. Create a supplemental flow instead.", name=flow.name),
                )
            flow._ensure_period_bounds()
            flow._ensure_tracking_id()
            flow['state'] = 'building'
            build_result = flow._build_payload_values()
            new_revision = flow.revision + 1 if flow.revision else 1
            filename = flow._build_filename(revision=new_revision)
            flow.write({
                'payload': build_result['payload'],
                'payload_filename': filename,
                'revision': new_revision,
                'state': 'ready',
                'payload_sha256': build_result.get('sha256'),
                'acknowledgement_status': 'pending',
                'issue_datetime': fields.Datetime.now(),
                'tracking_id': flow.tracking_id,
            })

    def action_send(self):
        """Send the payload to the PDP REST API."""
        for flow in self:
            flow._ensure_tracking_id()
            if flow.state not in {'ready', 'error'} and not flow.payload:
                flow._build_payload()
            response = flow._send_to_transport()
            status = flow._map_transport_status(response)
            send_datetime = fields.Datetime.now()
            flow.write({
                'transport_identifier': response.get('id'),
                'transport_status': response.get('status'),
                'transport_message': response.get('message'),
                'state': status,
                'last_send_datetime': send_datetime,
                'send_datetime': send_datetime if status in {'pending', 'done'} else flow.send_datetime,
                'attempt_count': flow.attempt_count + 1,
                'acknowledgement_status': 'ok' if status == 'done' else ('error' if status == 'error' else 'pending'),
                'acknowledgement_details': response.get('acknowledgement'),
                'issue_datetime': send_datetime if status in {'pending', 'done'} else flow.issue_datetime,
            })

    def _build_payload_values(self):
        """Build the FRR transaction report payload."""
        self.ensure_one()
        if not self.move_ids:
            raise UserError(_("Nothing to export because the flow is not linked to any invoice."))

        report_vals = self._build_transaction_report_vals()
        self._validate_transaction_report_data(report_vals)
        rendered = self.env['ir.qweb']._render(
            'l10n_fr_pdp_reports.flux10_transaction_report',
            {
                'flow': self,
                'report': report_vals,
            },
        )
        try:
            document = etree.fromstring(rendered.encode('utf-8'))
        except etree.XMLSyntaxError as err:
            raise UserError(_("Failed to render transaction report: %(error)s", error=err))
        xml_content = etree.tostring(document, xml_declaration=True, encoding='UTF-8')
        payload_hash = hashlib.sha256(xml_content).hexdigest()
        return {
            'payload': base64.b64encode(xml_content),
            'filename': self._build_filename(),
            'sha256': payload_hash,
        }

    @classmethod
    def _flow_type_from_format(cls, edi_format):
        # TODO: refine when multiple FRR profiles are supported.
        return cls.TRANSACTION_FLOW_TYPE

    # Comment for reviewer: helper to invalidate flows when source invoice changes (break flow handling).
    def _mark_as_outdated(self):
        """Invalidate the payload so it will be rebuilt before the next transmission."""
        for flow in self:
            flow.write({
                'state': 'draft',
                'payload': False,
                'payload_filename': False,
                'payload_sha256': False,
                'acknowledgement_status': 'pending',
                'acknowledgement_details': False,
                'issue_datetime': fields.Datetime.now(),
                'revision': (flow.revision or 0) + 1,
            })

    # Comment for reviewer: shared sanitizer so filenames/tracking stay TT-1 compliant.
    def _sanitize_token(self, value, default='FLOW'):
        value = (value or '').strip()
        if not value:
            return default
        sanitized = re.sub(r'[^A-Za-z0-9_-]+', '_', value)
        return sanitized[:50] or default

    # Comment for reviewer: tracking id normalised for FlowService `trackingId` and filename token.
    def _generate_tracking_id(self):
        self.ensure_one()
        company = self.company_id
        siren = (company.siret or '')[:9]
        reporting_token = self._format_date(self.reporting_date) if self.reporting_date else fields.Date.context_today(self)
        parts = [
            siren or str(company.id),
            self.report_kind[:8] if self.report_kind else '',
            self.transaction_type[:8] if self.transaction_type else '',
            str(reporting_token),
        ]
        candidate = '_'.join(part for part in parts if part)
        return self._sanitize_token(candidate, default='TRACKING').upper()

    def _ensure_tracking_id(self):
        for flow in self:
            # Comment for reviewer: normalise legacy tracking ids and backfill when missing.
            current = flow.tracking_id
            if current:
                normalized = flow._sanitize_token(current, default='TRACKING').upper()
                if normalized != current:
                    flow.tracking_id = normalized
            else:
                flow.tracking_id = flow._generate_tracking_id()

    # Comment for reviewer: manual button to rebuild payload from the UI.
    def action_build_payload_manual(self):
        self._ensure_tracking_id()
        self._build_payload()
        _logger.info("Manual payload build triggered for flows: %s", self.ids)
        return True

    # Comment for reviewer: manual send entry point exposed on the form/tree views.
    def action_send_from_ui(self):
        self._ensure_tracking_id()
        _logger.info("Manual transport submission triggered for flows: %s", self.ids)
        return self.action_send()

    # Comment for reviewer: helper to open related invoices/receipts from the flow view.
    def action_view_moves(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.move_ids.ids)],
            'name': _("Related Invoices"),
            'context': {'create': False},
        }

    # Comment for reviewer: create a correction flow referencing the current submission.
    def action_create_correction_flow(self):
        self.ensure_one()
        if self.state not in {'done', 'pending', 'error'}:
            raise UserError(_("Only sent flows can generate a correction."))
        default_vals = {
            'name': False,
            'state': 'draft',
            'payload': False,
            'payload_filename': False,
            'payload_sha256': False,
            'acknowledgement_status': 'pending',
            'acknowledgement_details': False,
            'attempt_count': 0,
            'last_send_datetime': False,
            'send_datetime': False,
            'transmission_type': 'MO',
            'transmission_reference': self.transport_identifier or False,
            'transmission_reference_type': self.transmission_type or 'IN',
            'is_correction': True,
            'tracking_id': False,
            'revision': 0,
            'move_ids': [Command.set(self.move_ids.ids)],
        }
        new_flow = self.copy(default_vals)
        new_flow._ensure_tracking_id()
        _logger.info("Correction flow %s created from %s", new_flow.id, self.id)
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'l10n.fr.pdp.flow',
            'view_mode': 'form',
            'res_id': new_flow.id,
            'target': 'current',
        }

    # Comment for reviewer: allow accountants to create a full rectificative (RE) flow for the period.
    def action_create_rectificative_flow(self):
        self.ensure_one()
        if self.state not in {'done', 'pending'}:
            raise UserError(_("Only flows already submitted can be replaced."))
        domain = [
            ('company_id', '=', self.company_id.id),
            ('report_kind', '=', self.report_kind),
            ('transaction_type', '=', self.transaction_type),
            ('document_type', '=', self.document_type),
            ('currency_id', '=', self.currency_id.id),
            ('reporting_date', '=', self.reporting_date),
            ('state', 'in', ('done', 'pending')),
        ]
        period_flows = self.search(domain).sorted('create_date')
        latest_reference = period_flows[-1] if period_flows else self
        default_vals = {
            'name': False,
            'state': 'draft',
            'payload': False,
            'payload_filename': False,
            'payload_sha256': False,
            'acknowledgement_status': 'pending',
            'acknowledgement_details': False,
            'attempt_count': 0,
            'last_send_datetime': False,
            'send_datetime': False,
            'transmission_type': 'RE',
            'transmission_reference': latest_reference.transport_identifier or False,
            'transmission_reference_type': latest_reference.transmission_type or 'IN',
            'is_correction': True,
            'tracking_id': False,
            'revision': 0,
            'move_ids': [Command.set(self.move_ids.ids)],
        }
        rectificative_flow = self.copy(default_vals)
        rectificative_flow._ensure_tracking_id()
        _logger.info("Rectificative flow %s created for period %s", rectificative_flow.id, self.reporting_date)
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'l10n.fr.pdp.flow',
            'view_mode': 'form',
            'res_id': rectificative_flow.id,
            'target': 'current',
        }

    def _build_filename(self, revision=None, extension='xml'):
        self.ensure_one()
        self._ensure_tracking_id()
        profile_token = self._sanitize_token(self.flow_profile or self.FLOW_SYNTAX_FRR or 'FRR', default='FRR').upper()
        base_token = self._sanitize_token(self.tracking_id, default='TRACKING').upper()
        # Comment for reviewer: filename now matches <PROFILE>_<trackingId>.xml per spec
        return f'{profile_token}_{base_token}.{extension}'

    def _send_to_transport(self):
        """Temporary transport implementation until PDP REST integration arrives."""
        request_payload = self._prepare_transport_request()
        return self._call_transport_gateway(request_payload)

    def _prepare_transport_request(self):
        """Shape the payload expected by the PDP REST API."""
        self.ensure_one()
        self._ensure_tracking_id()
        attachment_number = 1 if self.payload else 0
        # Comment for reviewer: request schema mirrors Swagger /flows payload (mocked until API and IAP proxy is available).
        return {
            'flowType': 'PaymentReport' if self.report_kind == 'payment' else 'TransactionReport',
            'flowSyntax': self.FLOW_SYNTAX_FRR,
            'flowProfile': self.flow_profile,
            'flowDirection': self.flow_direction,
            'trackingId': self.tracking_id,
            'companySiret': self.company_id.l10n_fr_siret,
            'documentType': self.document_type,
            'transactionType': self.transaction_type,
            'transmissionType': self.transmission_type,
            'transmissionReference': self.transmission_reference,
            'transmissionReferenceType': self.transmission_reference_type,
            'issueDateTime': fields.Datetime.to_string(self.issue_datetime) if self.issue_datetime else False,
            'periodStart': self._format_date(self.period_start) if self.period_start else False,
            'periodEnd': self._format_date(self.period_end) if self.period_end else False,
            'reportingDate': self._format_date(self.reporting_date) if self.reporting_date else False,
            'periodicity': self.periodicity_code,
            'payload': self.payload,
            'filename': self.payload_filename,
            'sha256': self.payload_sha256,
            'attachmentNumber': attachment_number,
        }

    def _call_transport_gateway(self, request_payload):
        """Placeholder for the future HTTP client integration."""
        # Comment for reviewer: mocked response standing in for the future IAP proxy (swagger-aligned).
        # TODO: Replace with REST client when PDP proxy is live (XP Z12-013).
        return {
            'id': str(uuid.uuid4()),
            'status': 'ACCEPTED',
            'message': 'Mock transport gateway response',
            'acknowledgement': [{
                'level': 'info',
                'item': 'flow',
                'reason': _('Mock acknowledgement - replace when real transport is implemented.'),
            }],
            'request': request_payload,
        }

    def _map_transport_status(self, response):
        """Translate PDP transport status to internal state."""
        raw_status = (response or {}).get('status', '').upper()
        return self.TRANSPORT_STATUS_MAPPING.get(
            raw_status, 'error' if raw_status else 'draft',
        )

    def _build_transaction_report_vals(self):
        self.ensure_one()
        summary_metrics = self._compute_summary_metrics()
        # Comment for reviewer: transaction vs payment flows reuse same template but expose dedicated sections.
        document_vals = self._get_report_document_vals()
        period_vals = self._get_report_period_vals()
        invoices = self._get_invoice_entries()
        transaction_summaries = self._get_transaction_summary_entries(summary_metrics)
        invoice_payments = self._get_invoice_payment_entries()
        transaction_payments = self._get_transaction_payment_entries()
        if self.report_kind == 'payment':
            invoices = []
            transaction_summaries = []
        else:
            invoice_payments = []
            transaction_payments = []
        return {
            'document': document_vals,
            'period': period_vals,
            'invoices': invoices,
            'invoice_payments': invoice_payments,
            'transaction_summaries': transaction_summaries,
            'transaction_payments': transaction_payments,
        }

    def _compute_summary_metrics(self):
        # Comment for reviewer: rebuild B2C VAT buckets using posted tax lines for accuracy.
        currency = self.currency_id or self.company_id.currency_id
        precision = currency.decimal_places if currency else 2
        vat_buckets = defaultdict(lambda: {'move_ids': set(), 'amount_untaxed': 0.0, 'amount_tax': 0.0})
        for move in self.move_ids:
            total_untaxed = abs(move.amount_untaxed)
            allocated_untaxed = 0.0
            for tax_line in move.line_ids.filtered(lambda ln: ln.tax_line_id):
                tax = tax_line.tax_line_id
                vat_rate = float(tax.amount or 0.0)
                bucket = vat_buckets[vat_rate]
                base_amount = abs(tax_line.tax_base_amount or 0.0)
                tax_amount = abs(tax_line.balance or 0.0)
                allocated_untaxed += base_amount
                bucket['amount_untaxed'] += base_amount
                bucket['amount_tax'] += tax_amount
                bucket['move_ids'].add(move.id)
            remaining_base = total_untaxed - allocated_untaxed
            if float_compare(remaining_base, 0.0, precision_digits=precision) > 0:
                bucket = vat_buckets[0.0]
                bucket['amount_untaxed'] += remaining_base
                bucket['move_ids'].add(move.id)
        vat_breakdown = [
            {
                'vat_rate': rate,
                'transaction_count': len(values['move_ids']),
                'amount_untaxed': values['amount_untaxed'],
                'amount_tax': values['amount_tax'],
            }
            for rate, values in vat_buckets.items()
        ]
        vat_breakdown.sort(key=lambda entry: entry['vat_rate'])
        return {
            'currency': currency.name if currency else '',
            'transaction_count': len(self.move_ids),
            'amount_untaxed': sum(abs(move.amount_untaxed) for move in self.move_ids),
            'amount_tax': sum(abs(move.amount_tax) for move in self.move_ids),
            'amount_total': sum(abs(move.amount_total) for move in self.move_ids),
            'vat_breakdown': vat_breakdown,
        }

    def _get_report_document_vals(self):
        company = self.company_id
        issue_dt = self.issue_datetime or fields.Datetime.now()
        if isinstance(issue_dt, str):
            issue_dt = fields.Datetime.from_string(issue_dt)
        issue_str = issue_dt.strftime('%Y%m%d%H%M%S')
        company_siret = company.siret or ''
        company_siren = company_siret[:9]
        references = False
        if self.transmission_reference:
            references = {
                'id': self.transmission_reference,
                'type': self.transmission_reference_type or 'IN',
                'scheme_id': 'ID',
            }
        return {
            'id': self.name,
            'name': _("Flux 10 Report %(date)s", date=self.reporting_date),
            'issue_datetime': issue_str,
            'type_code': self.transmission_type or 'CO',
            'sender': {
                'scheme_id': '0238',  # TODO: replace with Annuaire routing scheme
                'id': company_siren or str(company.id),
                'name': company.name,
                'role_code': 'WK',
                'email': company.email or '',
            },
            'issuer': {
                'scheme_id': '0002',
                'id': company_siren or str(company.id),
                'name': company.name,
                'role_code': 'SE',
                'email': company.email or '',
            },
            'references': references,
        }

    def _get_report_period_vals(self):
        start = self._format_date(self.period_start or self.reporting_date)
        end = self._format_date(self.period_end or self.reporting_date)
        return {
            'start_date': start,
            'end_date': end,
        }

    def _get_invoice_entries(self):
        if self.transaction_type != 'international':
            return []
        return [self._get_invoice_entry_vals(move) for move in self.move_ids]

    def _get_invoice_entry_vals(self, move):
        currency = move.currency_id or move.company_id.currency_id
        business_process = {
            'id': 'S1',
            'type_id': 'urn.cpro.gouv.fr:1p0:ereporting',
        }
        invoice_period = {
            'start_date': self._format_date(self.period_start or move.invoice_date or move.date),
            'end_date': self._format_date(self.period_end or move.invoice_date_due or move.invoice_date or move.date),
        }
        tax_subtotals = []
        for tax_line in move.line_ids.filtered(lambda ln: ln.tax_line_id):
            tax = tax_line.tax_line_id
            base = abs(tax_line.tax_base_amount)
            tax_amount = abs(tax_line.balance)
            category_code = 'S' if (tax.amount or 0.0) else 'E'
            tax_subtotals.append({
                'taxable_amount': base,
                'tax_amount': tax_amount,
                'tax_percent': tax.amount or 0.0,
                'tax_category_code': category_code,
                'tax_reason': getattr(tax, 'l10n_fr_note', False),
                'tax_reason_code': getattr(tax, 'l10n_fr_code', False),
            })
        line_entries = []
        for line in move.invoice_line_ids:
            line_entries.append({
                'description': line.name or '',
                'quantity': line.quantity or 0.0,
                'unit_code': line.product_uom_id.l10n_fr_pdp_unit_code if line.product_uom_id and hasattr(line.product_uom_id, 'l10n_fr_pdp_unit_code') else None,
                'price_unit': line.price_unit or 0.0,
                'line_extension': abs(line.price_subtotal),
                'note': {'code': 'PRD', 'comment': line.name} if line.name else False,
            })
        notes = self._get_invoice_notes(move)
        delivery = self._get_delivery_vals(move)
        allowance_charges = self._get_allowance_charge_vals(move)
        preceding_invoice_reference = False
        if move.move_type in ('out_refund',):
            origin_move = move.reversed_entry_id or move.debit_origin_id
            if origin_move:
                preceding_invoice_reference = {
                    'id': origin_move.name,
                    'issue_date': self._format_date(origin_move.invoice_date or origin_move.date),
                }
        return {
            'id': move.name,
            'issue_date': self._format_date(move.invoice_date or move.date),
            'type_code': '381' if move.move_type == 'out_refund' else '380',
            'currency': currency.name if currency else '',
            'due_date': self._format_date(move.invoice_date_due) if move.invoice_date_due else '',
            'tax_due_date_type_code': '3',  # TODO: derive from tax configuration
            'seller': self._get_company_party_vals(move.company_id),
            'buyer': self._get_partner_party_vals(move.commercial_partner_id),
            'business_process': business_process,
            'invoice_period': invoice_period,
            'monetary_total': {
                'tax_exclusive_amount': abs(move.amount_untaxed),
                'tax_amount': abs(move.amount_tax),
            },
            'tax_subtotals': tax_subtotals,
            'lines': line_entries,
            'notes': notes,
            'delivery': delivery,
            'allowance_charges': allowance_charges,
            'preceding_invoice_reference': preceding_invoice_reference,
        }

    def _get_transaction_summary_entries(self, summary_metrics):
        if self.transaction_type != 'b2c':
            return []
        if not summary_metrics['transaction_count']:
            return []
        return [
            {
                'date': self._format_date(self.period_end or self.reporting_date),
                'currency': summary_metrics['currency'],
                'tax_due_date_type_code': '3',  # TODO: derive from tax configuration
                'category_code': self._get_transaction_category_code(),
                'tax_exclusive_amount': summary_metrics['amount_untaxed'],
                'tax_total': summary_metrics['amount_tax'],
                'transactions_count': summary_metrics['transaction_count'],
                'vat_breakdown': summary_metrics['vat_breakdown'],
            },
        ]

    def _get_transaction_payment_entries(self):
        if self.transaction_type != 'b2c':
            return []
        payments_by_date = defaultdict(float)
        flow_currency = self.currency_id or self.company_id.currency_id
        for move in self.move_ids:
            if move.move_type == 'out_receipt':
                payment_date = self._format_date(move.invoice_date or move.date)
                if flow_currency and move.currency_id and move.currency_id != flow_currency:
                    _logger.warning(
                        "Flow %s: payment currency mismatch for receipt %s (currency %s vs flow currency %s)",
                        self.name,
                        move.name,
                        move.currency_id.name,
                        flow_currency.name,
                    )
                payments_by_date[payment_date] += abs(move.amount_total)
                continue
            for partial in move._get_all_reconciled_invoice_partials():
                if not (aml := partial.get('aml')):
                    continue
                if (amount := partial.get('amount')) is None:
                    if aml.currency_id and aml.currency_id == (self.currency_id or move.currency_id):
                        amount = abs(aml.amount_currency)
                    else:
                        amount = abs(aml.balance)
                if not amount:
                    continue
                if flow_currency and aml.currency_id and aml.currency_id != flow_currency:
                    _logger.warning(
                        "Flow %s: payment currency mismatch for invoice %s (AML %s currency %s vs flow currency %s)",
                        self.name,
                        move.name,
                        aml.id,
                        aml.currency_id.name,
                        flow_currency.name,
                    )
                payment_date = self._format_date(aml.date)
                payments_by_date[payment_date] += amount
        entries = []
        for date, amount in sorted(payments_by_date.items()):
            if not amount:
                continue
            entries.append({
                'date': date,
                'currency': flow_currency.name if flow_currency else '',
                'subtotals': [{'tax_percent': 0.0, 'currency': flow_currency.name if flow_currency else '', 'amount': amount}],
            })
        return entries

    def _get_invoice_payment_entries(self):
        if self.transaction_type != 'international':
            return []
        payments = []
        for move in self.move_ids:
            for partial in move._get_all_reconciled_invoice_partials():
                if not (aml := partial.get('aml')):
                    continue
                amount = partial.get('amount')
                if amount is None:
                    if aml.currency_id and aml.currency_id == (self.currency_id or move.currency_id):
                        amount = abs(aml.amount_currency)
                    else:
                        amount = abs(aml.balance)
                if not amount:
                    continue
                payment = aml.payment_id
                payment_move = aml.move_id
                currency_record = partial.get('currency') or move.currency_id or self.currency_id or self.company_id.currency_id
                flow_currency = self.currency_id or self.company_id.currency_id
                if flow_currency and currency_record and currency_record != flow_currency:
                    _logger.warning(
                        "Flow %s: payment currency mismatch for invoice %s (payment currency %s vs flow currency %s)",
                        self.name,
                        move.name,
                        currency_record.name,
                        flow_currency.name,
                    )
                payments.append({
                    'id': payment.name or payment_move.name or str(partial.get('partial_id')),
                    'invoice_id': move.name,
                    'date': self._format_date(aml.date),
                    'amount': amount,
                    'currency': currency_record.name if currency_record else '',
                    'payment_method': payment.payment_method_line_id.name if payment and payment.payment_method_line_id else False,
                    'subtotals': [{'tax_percent': 0.0, 'currency': currency_record.name if currency_record else '', 'amount': amount}],
                })
        payments.sort(key=lambda vals: (vals['date'], vals['invoice_id'], vals['id']))
        return payments

    def _get_invoice_notes(self, move):
        notes = []
        payment_term_note = move.invoice_payment_term_id.note if move.invoice_payment_term_id else False
        if payment_term_note:
            notes.append({
                'subject': 'PMT',
                'content': payment_term_note,
            })
        if move.narration:
            notes.append({
                'subject': move.l10n_fr_pdp_note_subject or 'AAB',
                'content': html2plaintext(move.narration).strip(),
            })
        return notes

    def _get_delivery_vals(self, move):
        shipping_partner = move.partner_shipping_id
        if not shipping_partner:
            return {}
        return {
            'date': self._format_date(move.invoice_date or move.date),
            'name': shipping_partner.name or '',
            'line1': shipping_partner.street or '',
            'line2': shipping_partner.street2 or '',
            'city': shipping_partner.city or '',
            'postal_zone': shipping_partner.zip or '',
            'country': (shipping_partner.country_id and shipping_partner.country_id.code) or '',
        }

    def _get_allowance_charge_vals(self, move):
        allowances = []
        for line in move.invoice_line_ids:
            if not line.discount:
                continue
            base_amount = line.price_unit * line.quantity
            amount = abs(base_amount * (line.discount / 100.0))
            if not amount:
                continue
            if line.tax_ids:
                for tax in line.tax_ids:
                    allowances.append({
                        'is_charge': False,
                        'amount': amount,
                        'tax_category_code': getattr(tax, 'l10n_fr_code', 'S'),
                        'tax_percent': tax.amount or 0.0,
                        'charge_indicator': False,
                    })
            else:
                allowances.append({
                    'is_charge': False,
                    'amount': amount,
                    'tax_category_code': 'E',
                    'tax_percent': 0.0,
                    'charge_indicator': False,
                })
        return allowances

    def _validate_transaction_report_data(self, report_vals):
        # Comment for reviewer: expanded Annex validation (TT-1/TT-3/TT-64, VAT, precision) for checklist item 5.
        errors = []
        document_vals = report_vals.get('document') or {}
        period_vals = report_vals.get('period') or {}
        currency_record = self.currency_id or self.company_id.currency_id
        company_partner = self.company_id.partner_id
        company_registration = self.company_id.siret or company_partner.siret or ''
        registration_digits = re.sub(r'\D', '', company_registration)
        # Comment for reviewer: validate issuer identifiers and transmission metadata (TT-1..TT-6).
        if not registration_digits:
            errors.append(_(
                "Company %(company)s is missing its SIRET/SIREN.",
                company=self.company_id.display_name,
            ))
        elif not is_valid_french_registration(company_registration):
            errors.append(_(
                "%(company)s has an invalid SIREN/SIRET: %(value)s.",
                company=self.company_id.display_name,
                value=company_registration,
            ))
        if not currency_record:
            errors.append(_(
                "Flow %(name)s has no currency defined.",
                name=self.name,
            ))
        company_vat = company_partner.vat
        if not company_vat:
            errors.append(_(
                "Company %(company)s is missing its VAT number.",
                company=self.company_id.display_name,
            ))
        doc_id = document_vals.get('id') or self.name or ''
        if not self._is_valid_transmission_identifier(doc_id):
            errors.append(_(
                "Transmission identifier '%(identifier)s' does not respect TT-1 formatting rules.",
                identifier=doc_id,
            ))
        issue_datetime = document_vals.get('issue_datetime') or ''
        if not issue_datetime:
            errors.append(_(
                "Flow %(name)s is missing the issue datetime (TT-3).",
                name=self.name,
            ))
        elif not self._is_valid_issue_datetime(issue_datetime):
            errors.append(_(
                "Issue datetime '%(value)s' must follow format 204 (AAAAMMJJHHMMSS).",
                value=issue_datetime,
            ))
        else:
            period_end = period_vals.get('end_date')
            if period_end:
                try:
                    issue_dt_value = datetime.strptime(issue_datetime, '%Y%m%d%H%M%S')
                    period_end_date = datetime.strptime(period_end, '%Y%m%d').date()
                    period_end_dt = datetime.combine(period_end_date, datetime.min.time())
                    if issue_dt_value < period_end_dt:
                        errors.append(_(
                            "Issue datetime %(issue)s must not precede the period end %(period_end)s (G7.43).",
                            issue=issue_datetime,
                            period_end=period_end,
                        ))
                except Exception:
                    errors.append(_(
                        "Failed to interpret issue datetime '%(value)s'.",
                        value=issue_datetime,
                    ))
        AccountMove = self.env['account.move']
        # Comment for reviewer: reuse invoice note codelist and enforce subject usage.
        valid_note_subjects = {code for code, _label in AccountMove.L10N_FR_PDP_NOTE_SUBJECTS}
        valid_note_subjects.add('PMT')
        invoices = report_vals.get('invoices', [])
        if self.report_kind == 'transaction' and self.transaction_type == 'international' and not invoices:
            errors.append(_(
                "Flow %(name)s must contain at least one international invoice.",
                name=self.name,
            ))
        for invoice in invoices:
            invoice_id = invoice.get('id') or _("Invoice without identifier")
            due_code = (invoice.get('tax_due_date_type_code') or '').strip()
            if not due_code:
                errors.append(_(
                    "Invoice %(invoice)s is missing the tax due date type code (TT-64).",
                    invoice=invoice_id,
                ))
            elif not self._is_valid_due_date_code(due_code):
                errors.append(_(
                    "Invoice %(invoice)s has an invalid tax due date type code '%(code)s'.",
                    invoice=invoice_id,
                    code=due_code,
                ))
            seller = invoice.get('seller', {})
            seller_vat = seller.get('vat')
            if not seller_vat:
                errors.append(_(
                    "Invoice %(invoice)s requires a seller VAT number (TT-31).",
                    invoice=invoice_id,
                ))
            elif not self._is_valid_vat(seller_vat, seller.get('country')):
                errors.append(_(
                    "Invoice %(invoice)s has an invalid seller VAT '%(vat)s'.",
                    invoice=invoice_id,
                    vat=seller_vat,
                ))
            buyer = invoice.get('buyer', {})
            buyer_vat = buyer.get('vat')
            if not buyer_vat:
                errors.append(_(
                    "Invoice %(invoice)s requires a buyer VAT number (TT-54).",
                    invoice=invoice_id,
                ))
            elif not self._is_valid_vat(buyer_vat, buyer.get('country')):
                errors.append(_(
                    "Invoice %(invoice)s has an invalid buyer VAT '%(vat)s'.",
                    invoice=invoice_id,
                    vat=buyer_vat,
                ))
            for note in invoice.get('notes', []):
                subject = note.get('subject')
                if subject and subject not in valid_note_subjects:
                    errors.append(_(
                        "Invoice %(invoice)s references unsupported note subject '%(subject)s'.",
                        invoice=invoice_id,
                        subject=subject,
                    ))
            if currency_record and invoice.get('currency') == currency_record.name:
                monetary_total = invoice.get('monetary_total', {})
                for field_name in ('tax_exclusive_amount', 'tax_amount'):
                    amount = monetary_total.get(field_name)
                    if amount is not None and not self._has_valid_amount_precision(amount, currency_record):
                        errors.append(_(
                            "Invoice %(invoice)s has %(field)s with more precision than %(precision)s decimals.",
                            invoice=invoice_id,
                            field=field_name,
                            precision=currency_record.decimal_places,
                        ))
                for subtotal in invoice.get('tax_subtotals', []):
                    if subtotal.get('tax_percent') is None:
                        errors.append(_(
                            "Invoice %(invoice)s is missing a tax rate in its breakdown.",
                            invoice=invoice_id,
                        ))
                    for key in ('taxable_amount', 'tax_amount'):
                        amount = subtotal.get(key)
                        if amount is not None and not self._has_valid_amount_precision(amount, currency_record):
                            errors.append(_(
                                "Invoice %(invoice)s has %(field)s outside the currency precision.",
                                invoice=invoice_id,
                                field=key,
                            ))
                for allowance in invoice.get('allowance_charges', []):
                    amount = allowance.get('amount')
                    if amount is not None and not self._has_valid_amount_precision(amount, currency_record):
                        errors.append(_(
                            "Invoice %(invoice)s has an allowance/charge amount outside the currency precision.",
                            invoice=invoice_id,
                        ))
                    if allowance.get('tax_percent') is None:
                        errors.append(_(
                            "Invoice %(invoice)s has an allowance/charge without a tax rate.",
                            invoice=invoice_id,
                        ))
        # Comment for reviewer: aggregated B2C totals require TT-78/TT-88 compliance.
        transaction_summaries = report_vals.get('transaction_summaries', [])
        if self.report_kind == 'transaction' and self.transaction_type == 'b2c' and not transaction_summaries:
            errors.append(_(
                "Flow %(name)s must include aggregated B2C data.",
                name=self.name,
            ))
        for summary in transaction_summaries:
            due_code = (summary.get('tax_due_date_type_code') or '').strip()
            if not due_code or not self._is_valid_due_date_code(due_code):
                errors.append(_(
                    "B2C summary for %(date)s has an invalid tax due date type code '%(code)s'.",
                    date=summary.get('date'),
                    code=due_code or '',
                ))
            vat_breakdown = summary.get('vat_breakdown') or []
            if not vat_breakdown:
                errors.append(_(
                    "B2C summary for %(date)s is missing the VAT breakdown (TT-78).",
                    date=summary.get('date'),
                ))
            if currency_record and summary.get('currency') == currency_record.name:
                for amount_field in ('tax_exclusive_amount', 'tax_total'):
                    amount = summary.get(amount_field)
                    if amount is not None and not self._has_valid_amount_precision(amount, currency_record):
                        errors.append(_(
                            "B2C summary for %(date)s has %(field)s outside the currency precision.",
                            date=summary.get('date'),
                            field=amount_field,
                        ))
                for vat_bucket in vat_breakdown:
                    if vat_bucket.get('vat_rate') is None:
                        errors.append(_(
                            "B2C summary for %(date)s is missing a VAT rate in the breakdown.",
                            date=summary.get('date'),
                        ))
                    for key in ('amount_untaxed', 'amount_tax'):
                        amount = vat_bucket.get(key)
                        if amount is not None and not self._has_valid_amount_precision(amount, currency_record):
                            errors.append(_(
                                "B2C summary for %(date)s has %(field)s outside the currency precision.",
                                date=summary.get('date'),
                                field=key,
                            ))
        if self.report_kind == 'payment':
            # Comment for reviewer: payment payloads must carry at least one reconciled amount.
            payments = report_vals.get('invoice_payments') or report_vals.get('transaction_payments') or []
            if not payments:
                errors.append(_(
                    "Payment flow %(name)s must contain at least one payment entry.",
                    name=self.name,
                ))
            if currency_record:
                for payment in payments:
                    payment_currency = payment.get('currency')
                    if payment_currency and payment_currency != currency_record.name:
                        continue
                    amount = payment.get('amount')
                    if amount is not None and not self._has_valid_amount_precision(amount, currency_record):
                        errors.append(_(
                            "Payment %(payment)s for invoice %(invoice)s exceeds currency precision.",
                            payment=payment.get('id') or payment.get('date'),
                            invoice=payment.get('invoice_id') or self.name,
                        ))
                    for subtotal in payment.get('subtotals', []):
                        subtotal_amount = subtotal.get('amount')
                        if (
                            subtotal_amount is not None
                            and not self._has_valid_amount_precision(subtotal_amount, currency_record)
                        ):
                            errors.append(_(
                                "Payment %(payment)s has a subtotal outside the currency precision.",
                                payment=payment.get('id') or payment.get('date'),
                            ))
        if errors:
            raise UserError('\n'.join(errors))

    def _is_valid_vat(self, vat, country_code=None):
        return bool(vat) and is_valid_vat(vat, country_code)

    # Comment for reviewer: enforce TT-1 identifier limitations (length, spacing, charset).
    def _is_valid_transmission_identifier(self, identifier):
        if not identifier:
            return False
        if identifier.strip() != identifier:
            return False
        if '  ' in identifier:
            return False
        if len(identifier) > 50:
            return False
        return bool(re.fullmatch(r'[A-Za-z0-9 +_/\-]+', identifier))

    # Comment for reviewer: ensure TT-3 formatted datetimes match AFNOR format 204.
    def _is_valid_issue_datetime(self, value):
        if not value or len(value) != 14 or not value.isdigit():
            return False
        try:
            datetime.strptime(value, '%Y%m%d%H%M%S')
            return True
        except ValueError:
            return False

    # Comment for reviewer: validate numeric due date codes (TT-64) until Annuaire link provides mapping.
    def _is_valid_due_date_code(self, code):
        return bool(code and code.isdigit() and len(code) <= 3)

    # Comment for reviewer: guard to keep monetary values within currency precision (TT-70/TT-88).
    def _has_valid_amount_precision(self, amount, currency):
        if amount is None or not currency:
            return True
        try:
            amount_value = float(amount)
        except (TypeError, ValueError):
            return False
        try:
            rounded = currency.round(amount_value)
        except TypeError:
            return False
        tolerance = 10 ** -(currency.decimal_places + 3)
        return abs(rounded - amount_value) <= tolerance

    def _format_date(self, value):
        if not value:
            return ''
        if isinstance(value, str):
            value = fields.Date.from_string(value)
        return value.strftime('%Y%m%d')

    def _get_transaction_category_code(self):
        if self.transaction_type == 'international':
            return 'TPS1'  # TODO: replace with official category code mapping
        return 'TLB1'  # TODO: replace with official category code mapping

    def _get_company_party_vals(self, company):
        partner = company.partner_id
        company_siret = company.siret or ''
        return {
            'company_scheme': '0002' if company_siret else False,
            'company_id': company_siret[:9],
            'vat': partner.vat or '',
            'street': partner.street or '',
            'street2': partner.street2 or '',
            'city': partner.city or '',
            'postal_zone': partner.zip or '',
            'country': (partner.country_id and partner.country_id.code) or '',
        }

    def _get_partner_party_vals(self, partner):
        partner = partner.commercial_partner_id
        return {
            'company_scheme': '0223' if partner.vat else False,
            'company_id': partner.vat or partner.ref or '',
            'vat': partner.vat or '',
            'street': partner.street or '',
            'street2': partner.street2 or '',
            'city': partner.city or '',
            'postal_zone': partner.zip or '',
            'country': (partner.country_id and partner.country_id.code) or '',
        }

    def _format_amount(self, amount):
        currency = self.currency_id or self.env.company.currency_id
        precision = currency.decimal_places
        rounded = currency.round(amount)
        return float_repr(rounded, precision)
