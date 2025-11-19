import psycopg2

from odoo import SUPERUSER_ID, api
from odoo.modules.registry import Registry


def log_xml(self, xml_string, func, name='Pos DPO pay Logger'):
    self.env.flush_all()
    db_name = self.env.cr.dbname

    try:
        with Registry(db_name).cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            IrLogging = env['ir.logging']
            IrLogging.sudo().create({
                'name': name,
                'type': 'server',
                'dbname': db_name,
                'level': 'DEBUG',
                'message': xml_string,
                'path': 'dpo',
                'func': func,
                'line': 1,
            })
    except psycopg2.Error:
        pass
