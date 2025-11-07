import re

from odoo import api, fields, models
from odoo.exceptions import ValidationError


def sanitize_account_number(acc_number):
    if acc_number:
        return re.sub(r'\W+', '', acc_number).upper()
    return False


class ResPartnerBank(models.Model):
    _name = 'res.partner.bank'
    _rec_name = 'acc_number'
    _description = 'Bank Account'
    _order = 'sequence, id'
    _rec_names_search = ['acc_number', 'bank_name', 'bank_bic']

    @api.model
    def get_supported_account_types(self):
        return self._get_supported_account_types()

    @api.model
    def _get_supported_account_types(self):
        return [('bank', self.env._('Normal'))]

    active = fields.Boolean(default=True)
    acc_type = fields.Selection(selection=lambda x: x.env['res.partner.bank'].get_supported_account_types(), compute='_compute_acc_type', string='Type', help='Bank account type: Normal or IBAN. Inferred from the bank account number.')
    acc_number_label = fields.Selection(selection=[
        ('all', "Account Number"),
        ('mx', "CLABE"),
        ('au', "PayID"),
    ], required=True, default='all')
    acc_number = fields.Char('Account Number', required=True, search='_search_acc_number')
    sanitized_acc_number = fields.Char(compute='_compute_sanitized_acc_number', string='Sanitized Account Number', readonly=True, store=True)
    acc_holder_name = fields.Char(string='Holder Name', help="Account holder name, in case it is different than the name of the Account Holder", compute='_compute_account_holder_name', readonly=False, store=True)
    partner_id = fields.Many2one('res.partner', "Partner", ondelete='cascade', index=True, domain=['|', ('is_company', '=', True), ('parent_id', '=', False)], required=True)
    allow_out_payment = fields.Boolean('Send Money', help='This account can be used for outgoing payments', default=False, copy=False, readonly=False)

    # bank fields
    bank_name = fields.Char()
    bank_street = fields.Char()
    bank_street2 = fields.Char()
    bank_zip = fields.Char()
    bank_city = fields.Char()
    bank_state_id = fields.Many2one('res.country.state', 'Fed. State', domain="[('country_id', '=?', bank_country_id)]")
    bank_country_id = fields.Many2one('res.country', compute='_compute_bank_country_id', store=True, readonly=False)
    bank_country_code = fields.Char(related='bank_country_id.code', string="Bank Country Code")
    bank_email = fields.Char()
    bank_phone = fields.Char()
    bank_bic = fields.Char(string="SWIFT", index=True)
    bank_idc_label = fields.Selection(selection=[
        ('all', "Clearing Number"),
        ('us', "Routing Number"),
        ('uk', "Sort Code"),
        ('ca', "Routing Number (EFT)"),
        ('mx', "ABM Code"),
        ('ae', "Routing Code Agent ID"),
        ('hk', "Bank Code"),
        ('sa', "Bank SARIE ID"),
        ('cl', "SBIF Code"),
        ('pe', "Branch Code"),
        ('jp', "Zengin Branch Code"),
        ('au', "BSB"),
    ], required=True, default='all')
    bank_idc = fields.Char('Bank Identifier Code')

    sequence = fields.Integer(default=10)
    currency_id = fields.Many2one('res.currency', string='Currency')
    company_id = fields.Many2one('res.company', 'Company', related='partner_id.company_id', store=True, readonly=True)
    note = fields.Text('Notes')
    color = fields.Integer(compute='_compute_color')

    _unique_number = models.Constraint(
        'unique(sanitized_acc_number, partner_id)',
        "The combination Account Number/Partner must be unique.",
    )

    @api.constrains('bank_idc_label', 'bank_idc')
    def _check_bank_idc(self):
        for bank in self:
            if bank.bank_country_code == 'US' and bank.bank_idc_label == 'all' and bank.bank_idc and not re.match(r'^\d{1,9}$', bank.bank_idc):
                raise ValidationError(self.env._("ABA/Routing should only contain numbers (maximum 9 digits)."))
            if bank.bank_idc_label == 'hk' and len(bank.bank_idc or '') != 3:
                raise ValidationError(self.env._("Bank code length must be 3 letters."))
            if bank.bank_idc_label == 'jp':
                if not bank.bank_idc.isdecimal():
                    raise ValidationError(self.env._("Zengin Branch Code must be a number."))
                if len(bank.bank_idc) != 3:
                    raise ValidationError(self.env._("Zengin Branch Code must be 3 digits long."))
            if bank.bank_idc_label == 'sa':
                if len(bank.bank_idc) != 4:
                    raise ValidationError(self.env._("Bank SARIE ID length must be 4 letters."))
                if not bank.bank_idc.isalpha() or not bank.bank_idc.isupper():
                    raise ValidationError(self.env._("Bank SARIE ID can only contain upper case English alphabets."))
            if bank.bank_idc_label == 'au':
                test_bsb = re.sub(r'( |-)', '', bank.bank_idc)
                if len(test_bsb) != 6 or not test_bsb.isdigit():
                    raise ValidationError(self.env._('BSB is not valid (expected format is "NNN-NNN"). Please rectify.'))

    def _get_bank_idc(self, idc_label):
        if not self:
            return None
        self.ensure_one()
        return self.bank_idc_label == idc_label and self.bank_idc

    @api.depends('acc_number')
    def _compute_sanitized_acc_number(self):
        for bank in self:
            bank.sanitized_acc_number = sanitize_account_number(bank.acc_number)

    @api.depends('partner_id.country_id')
    def _compute_bank_country_id(self):
        for bank in self:
            if bank.partner_id.country_id and not bank.bank_country_id:
                bank.bank_country_id = bank.partner_id.country_id

    def open_linked_partner_id(self):
        return self.partner_id._get_records_action()

    def _search_acc_number(self, operator, value):
        if operator in ('in', 'not in'):
            value = [sanitize_account_number(i) for i in value]
        else:
            value = sanitize_account_number(value)
        return [('sanitized_acc_number', operator, value)]

    @api.depends('acc_number')
    def _compute_acc_type(self):
        for bank in self:
            bank.acc_type = bank.retrieve_acc_type(bank.acc_number)

    @api.depends('partner_id.name')
    def _compute_account_holder_name(self):
        for bank in self:
            if not bank.acc_holder_name:
                bank.acc_holder_name = bank.partner_id.name

    @api.model
    def retrieve_acc_type(self, acc_number):
        """ To be overridden by subclasses in order to support other account_types.
        """
        return 'bank'

    @api.depends('acc_number', 'bank_name')
    def _compute_display_name(self):
        for acc in self:
            acc.display_name = f'{acc.acc_number} - {acc.bank_name}' if acc.bank_name else acc.acc_number

    @api.depends('allow_out_payment')
    def _compute_color(self):
        for bank in self:
            bank.color = 10 if bank.allow_out_payment else 1

    def _sanitize_vals(self, vals):
        if 'sanitized_acc_number' in vals:  # do not allow to write on sanitized directly
            vals['acc_number'] = vals.pop('sanitized_acc_number')
        if 'acc_number' in vals:
            vals['sanitized_acc_number'] = sanitize_account_number(vals['acc_number'])
        if vals.get('bank_bic'):
            vals['bank_bic'] = vals['bank_bic'].upper()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._sanitize_vals(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._sanitize_vals(vals)
        return super().write(vals)

    @api.onchange('bank_country_id')
    def _onchange_bank_country_id(self):
        if self.bank_country_id and self.bank_country_id != self.bank_state_id.country_id:
            self.bank_state_id = False

    @api.onchange('bank_state_id')
    def _onchange_bank_state_id(self):
        if self.bank_state_id.country_id:
            self.bank_country_id = self.bank_state_id.country_id

    def unlink(self):
        """
            Instead of deleting a bank account, we want to archive it since we cannot delete bank account that is linked
            to any entries
        """
        self.action_archive()
        return True
