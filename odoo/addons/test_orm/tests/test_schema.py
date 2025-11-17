from odoo.fields import Domain
from odoo.tests import tagged, common
from odoo.tools import SQL
from odoo.tools.translate import FIELD_TRANSLATE

from odoo.addons.base.models.ir_model import field_xmlid, model_xmlid, selection_xmlid


@tagged('at_install', '-post_install')  # LEGACY at_install
class TestReflection(common.TransactionCase):
    """ Test the reflection into 'ir.model', 'ir.model.fields', etc. """

    # def assertModelXID(self, record):
    #     """ Check the XML id of the given 'ir.model' record. """
    #     xid = model_xmlid('test_orm', record.model)
    #     self.assertEqual(record, self.env.ref(xid))

    # def assertFieldXID(self, record):
    #     """ Check the XML id of the given 'ir.model.fields' record. """
    #     xid = field_xmlid('test_orm', record.model, record.name)
    #     self.assertEqual(record, self.env.ref(xid))

    # def assertSelectionXID(self, record):
    #     """ Check the XML id of the given 'ir.model.fields.selection' record. """
    #     xid = selection_xmlid('test_orm', record.field_id.model, record.field_id.name, record.value)
    #     self.assertEqual(record, self.env.ref(xid))

    # def test_models_fields(self):
    #     """ check that all models and fields are reflected as expected. """
    #     model_names = [
    #         'decimal.precision.test',
    #         'domain.bool',
    #         'test_orm.any.child',
    #         'test_orm.any.parent',
    #         'test_orm.any.tag',
    #         'test_orm.attachment',
    #         'test_orm.attachment.host',
    #         'test_orm.autovacuumed',
    #         'test_orm.bar',
    #         'test_orm.binary_svg',
    #         'test_orm.cascade',
    #         'test_orm.category',
    #         'test_orm.city',
    #         'test_orm.company',
    #         'test_orm.company.attr',
    #         'test_orm.compute.container',
    #         'test_orm.compute.dynamic.depends',
    #         'test_orm.compute.inverse',
    #         'test_orm.compute.member',
    #         'test_orm.compute.onchange',
    #         'test_orm.compute.onchange.line',
    #         'test_orm.compute.readonly',
    #         'test_orm.compute.readwrite',
    #         'test_orm.compute.sudo',
    #         'test_orm.compute.unassigned',
    #         'test_orm.compute_editable',
    #         'test_orm.compute_editable.line',
    #         'test_orm.computed.modifier',
    #         'test_orm.country',
    #         'test_orm.course',
    #         'test_orm.create.performance',
    #         'test_orm.create.performance.line',
    #         'test_orm.creativework.book',
    #         'test_orm.creativework.edition',
    #         'test_orm.creativework.movie',
    #         'test_orm.crew',
    #         'test_orm.custom.table_query',
    #         'test_orm.custom.table_query_sql',
    #         'test_orm.custom.view',
    #         'test_orm.discussion',
    #         'test_orm.display',
    #         'test_orm.emailmessage',
    #         'test_orm.employer',
    #         'test_orm.empty_char',
    #         'test_orm.empty_int',
    #         'test_orm.field_with_caps',
    #         'test_orm.foo',
    #         'test_orm.group',
    #         'test_orm.hierarchy.head',
    #         'test_orm.hierarchy.node',
    #         'test_orm.indexed_translation',
    #         'test_orm.inverse_m2o_ref',
    #         'test_orm.lesson',
    #         'test_orm.message',
    #         'test_orm.mixed',
    #         'test_orm.mixin',
    #         'test_orm.model.all_access',
    #         'test_orm.model.no_access',
    #         'test_orm.model.some_access',
    #         'test_orm.model2.some_access',
    #         'test_orm.model3.some_access',
    #         'test_orm.model_a',
    #         'test_orm.model_active_field',
    #         'test_orm.model_b',
    #         'test_orm.model_binary',
    #         'test_orm.model_child',
    #         'test_orm.model_child_m2o',
    #         'test_orm.model_child_nocheck',
    #         'test_orm.model_constrained_unlinks',
    #         'test_orm.model_image',
    #         'test_orm.model_many2one_reference',
    #         'test_orm.model_parent',
    #         'test_orm.model_parent_m2o',
    #         'test_orm.model_selection_base',
    #         'test_orm.model_selection_non_stored',
    #         'test_orm.model_selection_related',
    #         'test_orm.model_selection_related_updatable',
    #         'test_orm.model_selection_required',
    #         'test_orm.model_selection_required_for_write_override',
    #         'test_orm.model_shared_cache_compute_line',
    #         'test_orm.model_shared_cache_compute_parent',
    #         'test_orm.modified',
    #         'test_orm.modified.line',
    #         'test_orm.monetary_base',
    #         'test_orm.monetary_custom',
    #         'test_orm.monetary_inherits',
    #         'test_orm.monetary_order',
    #         'test_orm.monetary_order_line',
    #         'test_orm.monetary_related',
    #         'test_orm.move',
    #         'test_orm.move_line',
    #         'test_orm.multi',
    #         'test_orm.multi.line',
    #         'test_orm.multi.line2',
    #         'test_orm.multi.tag',
    #         'test_orm.multi_compute_inverse',
    #         'test_orm.onchange.partial.view',
    #         'test_orm.one2many',
    #         'test_orm.one2many.line',
    #         'test_orm.order',
    #         'test_orm.order.line',
    #         'test_orm.partner',
    #         'test_orm.payment',
    #         'test_orm.person',
    #         'test_orm.person.account',
    #         'test_orm.pirate',
    #         'test_orm.precompute',
    #         'test_orm.precompute.combo',
    #         'test_orm.precompute.editable',
    #         'test_orm.precompute.line',
    #         'test_orm.precompute.monetary',
    #         'test_orm.precompute.readonly',
    #         'test_orm.precompute.required',
    #         'test_orm.prefetch',
    #         'test_orm.prefetch.line',
    #         'test_orm.prisoner',
    #         'test_orm.recursive',
    #         'test_orm.recursive.line',
    #         'test_orm.recursive.order',
    #         'test_orm.recursive.task',
    #         'test_orm.recursive.tree',
    #         'test_orm.related',
    #         'test_orm.related_bar',
    #         'test_orm.related_foo',
    #         'test_orm.related_inherits',
    #         'test_orm.related_translation_1',
    #         'test_orm.related_translation_2',
    #         'test_orm.related_translation_3',
    #         'test_orm.req_m2o',
    #         'test_orm.req_m2o_transient',
    #         'test_orm.selection',
    #         'test_orm.shared.compute',
    #         'test_orm.ship',
    #         'test_orm.state_mixin',
    #         'test_orm.team',
    #         'test_orm.team.member',
    #         'test_orm.transient_model',
    #         'test_orm.trigger.left',
    #         'test_orm.trigger.middle',
    #         'test_orm.trigger.right',
    #         'test_orm.unsearchable.o2m',
    #         'test_orm.user',
    #         'test_orm.view.str.id',
    #     ]
    #     ir_models = self.env['ir.model'].search([('model', 'in', model_names)])
    #     self.assertEqual(len(ir_models), len(model_names))
    #     for ir_model in ir_models:
    #         with self.subTest(model=ir_model.model):
    #             model = self.env[ir_model.model]
    #             self.assertModelXID(ir_model)
    #             self.assertEqual(ir_model.name, model._description or False)
    #             self.assertEqual(ir_model.state, 'manual' if model._custom else 'base')
    #             self.assertEqual(ir_model.transient, bool(model._transient))
    #             self.assertItemsEqual(ir_model.mapped('field_id.name'), list(model._fields))
    #             for ir_field in ir_model.field_id:
    #                 with self.subTest(field=ir_field.name):
    #                     field = model._fields[ir_field.name]
    #                     self.assertFieldXID(ir_field)
    #                     self.assertEqual(ir_field.model, field.model_name)
    #                     self.assertEqual(ir_field.field_description, field.string)
    #                     self.assertEqual(ir_field.help, field.help or False)
    #                     self.assertEqual(ir_field.ttype, field.type)
    #                     self.assertEqual(ir_field.state, 'manual' if field.manual else 'base')
    #                     self.assertEqual(ir_field.index, bool(field.index))
    #                     self.assertEqual(ir_field.store, bool(field.store))
    #                     self.assertEqual(ir_field.copied, bool(field.copy))
    #                     self.assertEqual(ir_field.related, field.related or False)
    #                     self.assertEqual(ir_field.readonly, bool(field.readonly))
    #                     self.assertEqual(ir_field.required, bool(field.required))
    #                     self.assertEqual(ir_field.selectable, bool(field.search or field.store))
    #                     self.assertEqual(FIELD_TRANSLATE.get(ir_field.translate or None, True), field.translate)
    #                     if field.relational:
    #                         self.assertEqual(ir_field.relation, field.comodel_name)
    #                     if field.type == 'one2many' and field.store:
    #                         self.assertEqual(ir_field.relation_field, field.inverse_name)
    #                     if field.type == 'many2many' and field.store:
    #                         self.assertEqual(ir_field.relation_table, field.relation)
    #                         self.assertEqual(ir_field.column1, field.column1)
    #                         self.assertEqual(ir_field.column2, field.column2)
    #                         relation = self.env['ir.model.relation'].search([('name', '=', field.relation)])
    #                         self.assertTrue(relation)
    #                         self.assertIn(relation.model.model, [field.model_name, field.comodel_name])
    #                     if field.type == 'selection':
    #                         selection = [(sel.value, sel.name) for sel in ir_field.selection_ids]
    #                         if isinstance(field.selection, list):
    #                             self.assertEqual(selection, field.selection)
    #                         else:
    #                             self.assertEqual(selection, [])
    #                         for sel in ir_field.selection_ids:
    #                             self.assertSelectionXID(sel)
    #
    #                     field_description = field.get_description(self.env)
    #                     if field.type in ('many2many', 'one2many'):
    #                         self.assertFalse(field_description['sortable'])
    #                         self.assertIsInstance(field_description['domain'], (list, str))
    #                     elif field.store and field.column_type:
    #                         self.assertEqual(field_description['sortable'], field.type != 'binary')


@tagged('at_install', '-post_install')
class TestSchema(common.TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.columns_data = cls._get_columns_data(cls, cls.env['test_schema.columns']._table)

    def _get_table_data(self, table_name):
        query = SQL("""
            SELECT table_catalog, table_schema, table_type,
                   user_defined_type_catalog, user_defined_type_schema,
                   user_defined_type_name, is_insertable_into, is_typed
              FROM information_schema.tables
             WHERE table_name=%(table_name)s
        """, table_name=table_name)

        self.cr.execute(query)

        return self.cr.dictfetchone()

    def _get_columns_data(self, table_name):
        query = SQL("""
            SELECT table_catalog, table_schema,
                   column_name, column_default, data_type, is_nullable, is_updatable,
                   character_maximum_length, numeric_precision,
                   numeric_precision_radix, numeric_scale,
                   datetime_precision, udt_catalog, udt_schema, udt_name
              FROM information_schema.columns
             WHERE table_name=%(table_name)s
            """, table_name=table_name,
        )

        return {row.pop('column_name'): row for row in self.env.execute_query_dict(query)}

    def _get_foreign_keys(self, table_name, column_name):
        query = SQL("""
            SELECT kcu.table_name as table_restricted_by_constraint,
                   kcu.column_name as column_restricted_by_constraint,
                   ccu.table_name as table_used_by_constraint,
                   ccu.column_name as column_used_by_constraint,
                   rc.delete_rule
              FROM information_schema.referential_constraints rc,
                   information_schema.key_column_usage kcu,
                   information_schema.constraint_column_usage ccu
             WHERE kcu.constraint_schema=rc.constraint_schema
               AND kcu.constraint_name=rc.constraint_name
               AND ccu.constraint_schema=rc.constraint_schema
               AND ccu.constraint_name=rc.constraint_name
               AND kcu.table_name=%(table_name)s
               AND kcu.column_name=%(column_name)s
        """, table_name=table_name, column_name=column_name)

        self.cr.execute(query)

        return self.cr.dictfetchone()

    def _expected_table_data(self, override=None):
        return {
            'is_insertable_into': 'YES',
            'is_typed': 'NO',
            'table_catalog': self.cr.dbname,
            'table_schema': 'public',
            'table_type': 'BASE TABLE',
            'user_defined_type_catalog': None,
            'user_defined_type_name': None,
            'user_defined_type_schema': None,
        } | (override or {})

    def _expected_column_data(self, override=None):
        return {
            'character_maximum_length': None,
            'column_default': None,
            'datetime_precision': None,
            'is_nullable': 'YES',
            'is_updatable': 'YES',
            'numeric_precision': None,
            'numeric_precision_radix': None,
            'numeric_scale': None,
            'table_catalog': self.cr.dbname,
            'table_schema': 'public',
            'udt_catalog': self.cr.dbname,
            'udt_schema': 'pg_catalog',
        } | (override or {})

    def test_table(self):
        table = self.env['test_schema.columns']._table

        self.assertEqual(
            self._get_table_data(table),
            self._expected_table_data(),
        )

        self.assertEqual(
            set(self.columns_data.keys()), {
                'binary_without_attachment', 'boolean', 'char', 'create_date', 'create_uid', 'currency_id',
                'date', 'datetime', 'float_double_precision', 'float_numeric', 'html', 'id',
                'image_without_attachment', 'integer', 'json', 'many2one', 'many2one_reference', 'monetary',
                'properties', 'properties_definition', 'reference', 'res_model', 'selection', 'text',
                'write_date', 'write_uid',
            },
        )

        for column in ('create_uid', 'write_uid'):
            self.assertEqual(
                self._get_foreign_keys(table, column), {
                    'table_restricted_by_constraint': table,
                    'column_restricted_by_constraint': column,
                    'table_used_by_constraint': 'res_users',
                    'column_used_by_constraint': 'id',
                    'delete_rule': 'SET NULL',
                },
            )

    def test_integer_field(self):
        self.assertEqual(
            self.columns_data.get('integer'),
            self._expected_column_data(override={
                'data_type': 'integer',
                'numeric_precision': 32,
                'numeric_precision_radix': 2,
                'numeric_scale': 0,
                'udt_name': 'int4',
            }),
        )

    def test_float_double_precision_field(self):
        self.assertEqual(
            self.columns_data.get('float_double_precision'),
            self._expected_column_data(override={
                'data_type': 'double precision',
                'numeric_precision': 53,
                'numeric_precision_radix': 2,
                'udt_name': 'float8',
            }),
        )

    def test_float_numeric_field(self):
        self.assertEqual(
            self.columns_data.get('float_numeric'),
            self._expected_column_data(override={
                'data_type': 'numeric',
                'numeric_precision_radix': 10,
                'udt_name': 'numeric',
            }),
        )

    def test_monetary_field(self):
        self.assertEqual(
            self.columns_data.get('monetary'),
            self._expected_column_data(override={
                'data_type': 'numeric',
                'numeric_precision_radix': 10,
                'udt_name': 'numeric',
            }),
        )

    def test_text_field(self):
        self.assertEqual(
            self.columns_data.get('text'),
            self._expected_column_data(override={
                'data_type': 'text',
                'udt_name': 'text',
            }),
        )

    def test_html_field(self):
        self.assertEqual(
            self.columns_data.get('html'),
            self._expected_column_data(override={
                'data_type': 'text',
                'udt_name': 'text',
            }),
        )

    def test_char_field(self):
        self.assertEqual(
            self.columns_data.get('char'),
            self._expected_column_data(override={
                'data_type': 'character varying',
                'udt_name': 'varchar',
            }),
        )

    def test_date_field(self):
        self.assertEqual(
            self.columns_data.get('date'),
            self._expected_column_data(override={
                'data_type': 'date',
                'datetime_precision': 0,
                'udt_name': 'date',
            }),
        )

    def test_datetime_field(self):
        self.assertEqual(
            self.columns_data.get('datetime'),
            self._expected_column_data(override={
                'data_type': 'timestamp without time zone',
                'datetime_precision': 6,
                'udt_name': 'timestamp',
            }),
        )

    def test_selection_field(self):
        self.assertEqual(
            self.columns_data.get('selection'),
            self._expected_column_data(override={
                'data_type': 'character varying',
                'udt_name': 'varchar',
            }),
        )

    def test_binary_field_with_attachment(self):
        self.assertIsNone(self.columns_data.get('binary_with_attachment'))

    def test_binary_field_without_attachment(self):
        self.assertEqual(
            self.columns_data.get('binary_without_attachment'),
            self._expected_column_data(override={
                'data_type': 'bytea',
                'udt_name': 'bytea',
            }),
        )

    def test_image_field_with_attachment(self):
        self.assertIsNone(self.columns_data.get('image_with_attachment'))

    def test_image_field_without_attachment(self):
        self.assertEqual(
            self.columns_data.get('image_without_attachment'),
            self._expected_column_data(override={
                'data_type': 'bytea',
                'udt_name': 'bytea',
            }),
        )

    def test_boolean_field(self):
        self.assertEqual(
            self.columns_data.get('boolean'),
            self._expected_column_data(override={
                'data_type': 'boolean',
                'udt_name': 'bool',
            }),
        )

    def test_id_field(self):
        self.assertEqual(
            self.columns_data.get('id'),
            self._expected_column_data(override={
                'column_default': "nextval('test_schema_columns_id_seq'::regclass)",
                'data_type': 'integer',
                'is_nullable': 'NO',
                'numeric_precision': 32,
                'numeric_precision_radix': 2,
                'numeric_scale': 0,
                'udt_name': 'int4',
            }),
        )

    def test_json_field(self):
        self.assertEqual(
            self.columns_data.get('json'),
            self._expected_column_data(override={
                'data_type': 'jsonb',
                'udt_name': 'jsonb',
            }),
        )

    def test_properties_field(self):
        self.assertEqual(
            self.columns_data.get('properties'),
            self._expected_column_data(override={
                'data_type': 'jsonb',
                'udt_name': 'jsonb',
            }),
        )

    def test_properties_definition_field(self):
        self.assertEqual(
            self.columns_data.get('properties_definition'),
            self._expected_column_data(override={
                'data_type': 'jsonb',
                'udt_name': 'jsonb',
            }),
        )

    def test_reference_field(self):
        self.assertEqual(
            self.columns_data.get('reference'),
            self._expected_column_data(override={
                'data_type': 'character varying',
                'udt_name': 'varchar',
            }),
        )

    def test_many2one_reference_field(self):
        self.assertEqual(
            self.columns_data.get('many2one_reference'),
            self._expected_column_data(override={
                'data_type': 'integer',
                'numeric_precision': 32,
                'numeric_precision_radix': 2,
                'numeric_scale': 0,
                'udt_name': 'int4',
            }),
        )

    def test_many2one_field(self):
        self.assertEqual(
           self.columns_data.get('many2one'),
            self._expected_column_data(override={
                'data_type': 'integer',
                'numeric_precision': 32,
                'numeric_precision_radix': 2,
                'numeric_scale': 0,
                'udt_name': 'int4',
            }),
        )

        self.assertEqual(
            self._get_foreign_keys(self.env['test_schema.relations']._table, 'many2one'), {
                'table_restricted_by_constraint': 'test_schema_relations',
                'column_restricted_by_constraint': 'many2one',
                'table_used_by_constraint': 'test_schema_columns',
                'column_used_by_constraint': 'id',
                'delete_rule': 'SET NULL',
            },
        )

    def test_one2many_field(self):
        self.assertIsNone(self.columns_data.get('one2many'))

    def test_many2many_field(self):
        model = self.env['test_schema.columns']
        join_table = type(model).many2many
        comodel = self.env[join_table.comodel_name]

        self.assertIsNone(self.columns_data.get('many2many'))

        self.assertEqual(
            self._get_table_data(join_table.relation),
            self._expected_table_data(),
        )

        join_table_columns_data = self._get_columns_data(join_table.relation)

        self.assertEqual(
            join_table_columns_data.get(join_table.column1),
            self._expected_column_data(override={
                'data_type': 'integer',
                'is_nullable': 'NO',
                'numeric_precision': 32,
                'numeric_precision_radix': 2,
                'numeric_scale': 0,
                'udt_name': 'int4',
            }),
        )

        self.assertEqual(
            join_table_columns_data.get(join_table.column2),
            self._expected_column_data(override={
                'data_type': 'integer',
                'is_nullable': 'NO',
                'numeric_precision': 32,
                'numeric_precision_radix': 2,
                'numeric_scale': 0,
                'udt_name': 'int4',
            }),
        )

        self.assertEqual(
            self._get_foreign_keys(join_table.relation, join_table.column1), {
                'table_restricted_by_constraint': join_table.relation,
                'column_restricted_by_constraint': join_table.column1,
                'table_used_by_constraint': model._table,
                'column_used_by_constraint': 'id',
                'delete_rule': 'CASCADE',
            },
        )

        self.assertEqual(
            self._get_foreign_keys(join_table.relation, join_table.column2), {
                'table_restricted_by_constraint': join_table.relation,
                'column_restricted_by_constraint': join_table.column2,
                'table_used_by_constraint': comodel._table,
                'column_used_by_constraint': 'id',
                'delete_rule': 'CASCADE',
            },
        )

    # def test_20_unique_indexes(self):
    #     """ Test uniqueness of indexes:
    #     - test_orm.order.line_short_field_name
    #     - test_orm.order.line.short_field_name
    #     """
    #     tablenames = ('test_orm_order', 'test_orm_order_line')
    #     self.env.cr.execute("""
    #         SELECT tablename
    #         FROM pg_indexes
    #         WHERE tablename IN %s AND indexdef LIKE %s
    #     """, [tablenames, '%short_field_name%'])
    #     tables = {table for table, in self.env.cr.fetchall()}
    #     self.assertEqual(tables, {'test_orm_order', 'test_orm_order_line'})

    # def test_21_too_long_indexes(self):
    #     """ Test too long indexes name:
    #
    #     Both indexes share same truncated name
    #     'test_orm_order_line__very_very_very_very_very_long_field_nam'
    #     if no strategy is done to avoid duplicate too long index names
    #
    #     -  test_orm.order.line.very_very_very_very_very_long_field_name_1
    #     -> test_orm_order_line__very_very_very_very_very_long_field_name_1_index
    #     => test_orm_order_line__very_very_very_very_very_long_ea4b39c9
    #
    #     -  test_orm.order.line.very_very_very_very_very_long_field_name_2
    #     -> test_orm_order_line__very_very_very_very_very_long_field_name_2_index
    #     => test_orm_order_line__very_very_very_very_very_long_dba32354
    #     """
    #     self.env.cr.execute("""
    #         SELECT COUNT(*)
    #         FROM pg_indexes
    #         WHERE tablename = 'test_orm_order_line' AND indexdef LIKE %s
    #     """, ['%very_very_very_very_long_field_name%'])
    #     nb_field_index, = self.env.cr.fetchone()
    #     self.assertEqual(nb_field_index, 2)

    # def test_one2many_domain(self):
    #     model = self.env['test_orm.inverse_m2o_ref']
    #     field = model._fields['model_ids']
    #     self.assertEqual(
    #         field.get_comodel_domain(model),
    #         Domain('const', '=', True) & Domain('res_model', '=', model._name),
    #     )
    #     self.assertEqual(
    #         field.get_description(self.env, ['domain'])['domain'],
    #         "([('const', '=', True)]) + ([('res_model', '=', 'test_orm.inverse_m2o_ref')])",
    #         "res_model should appear in the descripton of the domain",
    #     )
