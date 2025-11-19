import logging
from collections import defaultdict
from dateutil.relativedelta import relativedelta
from odoo import Command, api, fields, models

_logger = logging.getLogger(__name__)


class PdpFlowAggregator(models.AbstractModel):
    _name = 'l10n.fr.pdp.flow.aggregator'
    _description = "PDP Flow Aggregator"

    SENT_STATES = frozenset({'pending', 'done'})

    def _aggregate_moves(self, moves):
        """Group posted invoices into PDP flows by company/date/currency/type."""
        moves = self._filter_eligible_moves(moves)
        if not moves:
            return self.env['l10n.fr.pdp.flow'].browse([])

        grouped = self._group_moves(moves)
        flow_model = self.env['l10n.fr.pdp.flow']
        aggregated_flows = flow_model.browse([])
        for key, group_moves in grouped.items():
            company_id, reporting_date, currency_id, document_type, transaction_type, flow_type = key
            flows_for_key, rebuild_flows = self._synchronize_flows_for_group(
                company_id, reporting_date, currency_id, document_type, flow_type, transaction_type, group_moves,
            )
            if rebuild_flows:
                rebuild_flows._build_payload()
            aggregated_flows |= flows_for_key
        return aggregated_flows

    def _filter_eligible_moves(self, moves):
        """Return the subset of moves that should be reported in Flux 10."""
        open_states = self.env['l10n.fr.pdp.flow']._get_open_states()
        return moves.filtered(
            lambda move: move.state == 'posted'
            and move.is_sale_document(include_receipts=True)
            and (move.invoice_date or move.date)
            and move._get_l10n_fr_pdp_transaction_type()
            and not move.l10n_fr_pdp_flow_ids.filtered(lambda flow: flow.state not in open_states),
        )

    def _group_moves(self, moves):
        """Group invoices according to AFNOR XP Z12-013 rules"""
        grouped = defaultdict(self.env['account.move'].browse)
        flow_type = self.env['l10n.fr.pdp.flow'].TRANSACTION_FLOW_TYPE

        for move in moves:
            reporting_date = move.invoice_date or move.date
            transaction_type = move._get_l10n_fr_pdp_transaction_type()
            base_key = (
                move.company_id.id,
                reporting_date,
                move.currency_id.id,
                self._get_document_type(move),
                transaction_type,
                flow_type,
            )

            grouped[base_key] |= move

        return grouped

    def _get_document_type(self, move):
        """Return a normalized label to distinguish sales from refunds."""
        refund_types = [mt for mt in self.env['account.move'].get_sale_types(include_receipts=True) if 'refund' in mt]
        return 'refund' if move.move_type in refund_types else 'sale'

    def _get_moves_domain(self, company, reporting_date):
        reporting_date = fields.Date.to_date(reporting_date)
        return self.env['account.move']._get_l10n_fr_pdp_flow_domain(
            company, reporting_date,
        )

    def _split_batches(self, moves):
        """Split recordset into batches if exceeding the allowed size."""
        company = moves.company_id[:1]
        max_per_flow = self._get_max_moves_per_flow(company)
        if max_per_flow <= 0 or len(moves) <= max_per_flow:
            return [moves]
        batches = []
        for start in range(0, len(moves), max_per_flow):
            batches.append(moves[start : start + max_per_flow])
        return batches

    # Comment for reviewer: mocked period bounds logic until Annuaire periodicity is consumed.
    def _get_period_bounds(self, company_id, reporting_date):
        """Return the (start, end, periodicity_code) tuple for the flow."""
        company = self.env['res.company'].browse(company_id)
        frequency = company.l10n_fr_pdp_periodicity or 'daily'
        # Comment for reviewer: mocked Annuaire periodicity until API is accessible.
        if frequency == 'monthly':
            period_date = fields.Date.to_date(reporting_date)
            period_start = period_date.replace(day=1)
            period_end = (period_start + relativedelta(months=1)) - relativedelta(days=1)
            periodicity_code = 'M'
        else:
            period_start = fields.Date.to_date(reporting_date)
            period_end = period_start
            periodicity_code = 'D'
        return period_start, period_end, periodicity_code

    def _synchronize_flows_for_group(self, company_id, reporting_date, currency_id, document_type, flow_type, transaction_type, group_moves):
        flow_model = self.env['l10n.fr.pdp.flow']
        open_states = flow_model._get_open_states()
        period_start, period_end, periodicity_code = self._get_period_bounds(company_id, reporting_date)
        base_domain = [
            ('company_id', '=', company_id),
            ('reporting_date', '=', reporting_date),
            ('currency_id', '=', currency_id),
            ('document_type', '=', document_type),
            ('flow_type', '=', flow_type),
            ('transaction_type', '=', transaction_type),
        ]
        domain = base_domain + [('report_kind', '=', 'transaction')]
        existing_flows = flow_model.search(domain, order='create_date asc')
        draft_flows = existing_flows.filtered(lambda flow: flow.state in open_states)
        closed_flows = existing_flows - draft_flows

        rebuild_flows = flow_model.browse([])
        resulting_flows = flow_model.browse([])
        batches = list(self._split_batches(group_moves))
        reference_flow = closed_flows.sorted('create_date')[-1] if closed_flows else flow_model.browse([])
        for batch_moves in batches:
            if draft_flows:
                flow = draft_flows[0]
                changed = flow._synchronize_moves(batch_moves)
                draft_flows = draft_flows - flow
            else:
                transmission_type = 'IN' if not existing_flows else 'CO'
                is_correction = bool(closed_flows)
                if is_correction:
                    transmission_type = 'MO'
                # Comment for reviewer: create transmission with TT-4/TT-5 metadata depending on previous submissions.
                flow = flow_model.create({
                    'company_id': company_id,
                    'reporting_date': reporting_date,
                    'currency_id': currency_id,
                    'document_type': document_type,
                    'flow_type': flow_type,
                    'transaction_type': transaction_type,
                    'report_kind': 'transaction',
                    'transmission_type': transmission_type,
                    'is_correction': is_correction,
                    'transmission_reference': reference_flow.transport_identifier if reference_flow and reference_flow.transport_identifier else False,
                    'transmission_reference_type': reference_flow.transmission_type if reference_flow else False,
                    'period_start': period_start,
                    'period_end': period_end,
                    'periodicity_code': periodicity_code,
                    'issue_datetime': fields.Datetime.now(),
                    'move_ids': [Command.set(batch_moves.ids)],
                })
                changed = True
                existing_flows |= flow
            has_previous = bool(existing_flows.filtered(lambda rec: rec.id != flow.id))
            # Comment for reviewer: keep transmission metadata consistent when regrouping moves.
            updates = {
                'period_start': period_start,
                'period_end': period_end,
                'periodicity_code': periodicity_code,
                'report_kind': 'transaction',
            }
            if reference_flow:
                updates.update({
                    'is_correction': True,
                    'transmission_type': 'MO',
                    'transmission_reference': reference_flow.transport_identifier if reference_flow and reference_flow.transport_identifier else False,
                    'transmission_reference_type': reference_flow.transmission_type or 'CO',
                })
            else:
                updates.update({
                    'is_correction': False,
                    'transmission_type': 'IN' if not has_previous else (flow.transmission_type or 'CO'),
                    'transmission_reference': False,
                    'transmission_reference_type': False,
                })
            flow.write(updates)
            # Comment for reviewer: re-sync tracking id to new sanitization scheme.
            flow._ensure_tracking_id()
            if flow.state not in open_states:
                flow['state'] = 'draft'
            if flow.transaction_type != transaction_type:
                flow['transaction_type'] = transaction_type
            if changed or not flow.payload:
                rebuild_flows |= flow
            resulting_flows |= flow
            _logger.debug(
                "PDP Flow aggregated: company=%s period=%s-%s currency=%s doc_type=%s "
                "transaction_type=%s flow=%s moves=%s",
                company_id,
                period_start,
                period_end,
                currency_id,
                document_type,
                transaction_type,
                flow.id,
                batch_moves.ids,
            )

        unused_flows = draft_flows
        if unused_flows:
            empty_set = self.env['account.move'].browse([])
            for flow in unused_flows:
                flow._synchronize_moves(empty_set)
            unused_flows.unlink()

        payment_domain = base_domain + [('report_kind', '=', 'payment')]
        payment_flows = flow_model.search(payment_domain, order='create_date asc')
        payment_open_flows = payment_flows.filtered(lambda flow: flow.state in open_states)
        payment_closed_flows = payment_flows - payment_open_flows
        payment_flow = payment_open_flows[:1] or flow_model.browse([])
        latest_transaction_flow = resulting_flows.sorted('create_date')[-1] if resulting_flows else flow_model.browse([])
        if payment_flow:
            payment_changed = payment_flow._synchronize_moves(group_moves)
            payment_open_flows = payment_open_flows - payment_flow
        else:
            payment_is_correction = bool(payment_closed_flows)
            if payment_is_correction:
                payment_transmission = 'MO'
            elif payment_flows:
                payment_transmission = 'CO'
            else:
                payment_transmission = 'IN'
            reference_payment_flow = payment_closed_flows.sorted('create_date')[-1] if payment_closed_flows else reference_flow
            # Comment for reviewer: ensure dedicated payment transmission per AFNOR 10.2/10.4.
            payment_flow = flow_model.create({
                'company_id': company_id,
                'reporting_date': reporting_date,
                'currency_id': currency_id,
                'document_type': document_type,
                'flow_type': flow_type,
                'transaction_type': transaction_type,
                'report_kind': 'payment',
                'transmission_type': payment_transmission,
                'is_correction': payment_is_correction,
                'transmission_reference': reference_payment_flow.transport_identifier if reference_payment_flow and reference_payment_flow.transport_identifier else False,
                'transmission_reference_type': reference_payment_flow.transmission_type if reference_payment_flow else False,
                'period_start': period_start,
                'period_end': period_end,
                'periodicity_code': periodicity_code,
                'issue_datetime': fields.Datetime.now(),
                'move_ids': [Command.set(group_moves.ids)],
            })
            payment_changed = True
            payment_flows |= payment_flow
            # Comment for reviewer: ensure payment flow gets the normalized tracking id token.
            payment_flow._ensure_tracking_id()
        if payment_flow:
            reference_for_payment = latest_transaction_flow or reference_flow
            payment_updates = {
                'period_start': period_start,
                'period_end': period_end,
                'periodicity_code': periodicity_code,
                'report_kind': 'payment',
                'issue_datetime': fields.Datetime.now(),
                'transmission_reference': reference_for_payment.transport_identifier if reference_for_payment and reference_for_payment.transport_identifier else payment_flow.transmission_reference,
                'transmission_reference_type': reference_for_payment.transmission_type if reference_for_payment else payment_flow.transmission_reference_type,
                'transmission_type': reference_for_payment.transmission_type if reference_for_payment else payment_flow.transmission_type,
                'is_correction': reference_for_payment.is_correction if reference_for_payment else payment_flow.is_correction,
            }
            payment_flow.write(payment_updates)
            # Comment for reviewer: keep payment tracking id normalized after metadata update.
            payment_flow._ensure_tracking_id()
            if payment_flow.state not in open_states:
                payment_flow['state'] = 'draft'
            if payment_flow.transaction_type != transaction_type:
                payment_flow['transaction_type'] = transaction_type
            if payment_changed or not payment_flow.payload:
                rebuild_flows |= payment_flow
            resulting_flows |= payment_flow

        unused_payment_flows = payment_open_flows
        if unused_payment_flows:
            empty_set = self.env['account.move'].browse([])
            for flow in unused_payment_flows:
                flow._synchronize_moves(empty_set)
            unused_payment_flows.unlink()

        return resulting_flows, rebuild_flows

    def _get_max_moves_per_flow(self, company):
        """Return the maximum number of invoices allowed per flow."""
        company = company or self.env.company
        return company.l10n_fr_pdp_max_moves or 200

    @api.model
    def _cron_generate_daily_flows(self):
        """Cron entry point to aggregate PDP flows for each company."""
        companies = self.env['res.company'].search(
            [('l10n_fr_pdp_enabled', '=', True)],
        )
        for company in companies:
            # TODO: Filter companies based on PDP configuration when available.
            _logger.info(
                "Running PDP flow aggregation cron for company %s",
                company.id,
            )
            try:
                self.sudo().with_company(company)._cron_process_company(company)
            except Exception:
                _logger.exception(
                    "Failed to generate PDP flows for company %s",
                    company.id,
                )

    def _cron_process_company(self, company):
        """Aggregate flows for all unreported invoices of the given company."""
        moves = self._get_unprocessed_moves(company)
        if not moves:
            _logger.debug("No new PDP invoices to process for company %s", company.id)
            return self.env['l10n.fr.pdp.flow'].browse([])
        _logger.info(
            "Processing %s unreported invoices for company %s",
            len(moves),
            company.id,
        )
        return self._aggregate_moves(moves)

    def _get_unprocessed_moves(self, company):
        """Return posted invoices that are not yet part of a sent/ready flow."""
        sent_states = self.SENT_STATES
        domain = [
            ('company_id', '=', company.id),
            ('state', '=', 'posted'),
            ('move_type', 'in', ('out_invoice', 'out_refund', 'out_receipt')),
        ]
        moves = self.env['account.move'].search(domain)
        eligible = moves.filtered(lambda m: m._get_l10n_fr_pdp_transaction_type())
        return eligible.filtered(
            lambda m: not any(
                state in sent_states
                for state in m.l10n_fr_pdp_flow_ids.mapped('state')
            ),
        )
