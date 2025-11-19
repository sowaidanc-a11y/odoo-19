from odoo import fields, models


class Test_Schema(models.Model):
    _name = 'test_schema.columns'
    _description = 'Test Schema Columns'

    currency_id = fields.Many2one('res.currency')  # Needed for the monetary field.
    res_model = fields.Char()  # Needed for the many2one_reference field.

    # Numeric Fields
    integer = fields.Integer()
    float_double_precision = fields.Float()
    float_numeric = fields.Float(digits=(0, False))
    monetary = fields.Monetary()

    # Textual Fields
    char = fields.Char()
    html = fields.Html()
    text = fields.Text()

    # Temporal Fields
    date = fields.Date()
    datetime = fields.Datetime()

    # Selection Fields
    selection = fields.Selection(selection=[('option_1', 'Option 1')])

    # Binary Fields
    binary_with_attachment = fields.Binary()
    binary_without_attachment = fields.Binary(attachment=False)
    image_with_attachment = fields.Image()
    image_without_attachment = fields.Image(attachment=False)

    # Misc Fields
    boolean = fields.Boolean()
    id = fields.Id()
    json = fields.Json()

    # Properties Fields
    properties = fields.Properties()
    properties_definition = fields.PropertiesDefinition()

    # Reference Fields
    reference = fields.Reference(selection=[('option_1', 'Option 1')])
    many2one_reference = fields.Many2oneReference(model_field="res_model")

    # Relational Fields
    one2many = fields.One2many(comodel_name='test_schema.relations', inverse_name='many2one')
    many2one = fields.Many2one(comodel_name="test_schema.relations")
    many2many = fields.Many2many(comodel_name='test_schema.relations')

    # Attributes
    required = fields.Char(required=True)
    size = fields.Char(size=3)

    index_btree = fields.Char(index='btree')
    index_btree_not_null = fields.Char(index='btree_not_null')
    index_trigram = fields.Char(index='trigram')
    index_unique = fields.Char(index=True)
    very_very_very_very_very_long_field_name_1 = fields.Integer(index=True)
    very_very_very_very_very_long_field_name_2 = fields.Integer(index=True)


class Test_Schema_Relations(models.Model):
    # This model is used to set up 'test_schema.columns' relations.
    _name = 'test_schema.relations'
    _description = 'Test Schema Relations'

    one2many = fields.One2many(comodel_name='test_schema.columns', inverse_name='many2one')
    many2one = fields.Many2one(comodel_name='test_schema.columns')
    many2many = fields.Many2many(comodel_name="test_schema.columns")


class Test_Schema_Index(models.Model):
    # This model is used to set up the test for the uniques of indexes.
    _name = 'test_schema.columns.index'
    _description = 'Test Schema Columns Index'

    unique = fields.Char(index=True)
