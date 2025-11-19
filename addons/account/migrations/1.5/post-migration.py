import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def get_account_by_code(env, original_account, company_id):
    domain = [
        ('code', '=', original_account.code),
        ('company_ids', 'in', company_id),
    ]

    return env['account.account'].with_company(company_id).search(domain, limit=1).id


def migrate(cr, version):
    if not version:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})

    Rounding = env['account.cash.rounding']
    Move = env['account.move']

    rounding_company = {}

    # POS Configs which use the rounding method
    cr.execute("SELECT 1 FROM information_schema.tables WHERE table_name = 'pos_config'")
    pos_installed = bool(cr.fetchone())
    if pos_installed:
        cr.execute("""
            SELECT rounding_method, company_id
            FROM pos_config
            WHERE rounding_method IS NOT NULL
        """)
        for row in cr.fetchall():
            rounding_id = row[0]
            company_id = row[1]
            rounding_company.setdefault(rounding_id, set()).add(company_id)

    # Account moves which use the rounding method
    moves = Move.search([('invoice_cash_rounding_id', '!=', False)])
    for mv in moves:
        rounding_company.setdefault(mv.cash_rounding_id.id, set()).add(mv.company_id.id)

    for rounding in Rounding.search([]):
        companies = rounding_company.get(rounding.id)

        if not companies:
            _logger.info(
                "Migration: Rounding method %s (id %s) is not used in any POS or account move. Will assign the first comapny in env",
                rounding.name, rounding.id,
            )
            if not rounding.company_id:
                company = env['res.company'].serach([], limit=1)
                if company:
                    rounding.write({'company_id': company.id})
            continue

        if len(companies) == 1:
            company_id = next(iter(companies))
            rounding.company_id = company_id
            continue

        # Multiple companies use the rounding method
        # Will duplicate it for each company
        cloneid = 0
        for company_id in companies:
            cloneid = cloneid + 1
            name = rounding.name + str(cloneid)
            profit_account_id = rounding.profit_account_id.id
            loss_account_id = rounding.loss_account_id.id
            if not company_id in rounding.profit_account_id.company_ids.ids:
                profit_account_id = get_account_by_code(env, rounding.profit_account_id, company_id)
            if not company_id in rounding.loss_account_id.company_ids.ids:
                loss_account_id = get_account_by_code(env, rounding.loss_account_id, company_id)

            clone = rounding.copy({
                'company_id': company_id,
                'name': name,
            })
            clone.with_company(company_id).write({
                'profit_account_id': profit_account_id,
                'loss_account_id': loss_account_id,
            })

            if pos_installed:
                cr.execute("""
                    UPDATE pos_config
                    SET rounding_method = %s
                    WHERE rounding_method = %s AND company_id = %s
                """, (clone.id, rounding.id, company_id))

            Move.search([
                ('invoice_cash_rounding_id', '=', rounding.id),
                ('company_id', '=', company_id),
            ]).write({'invoice_cash_rounding_id': clone.id})

        rounding.unlink()
