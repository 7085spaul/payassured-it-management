from datetime import date, timedelta
from decimal import Decimal
from unittest import TestCase

from backend.main import app
from backend.metrics import dashboard, license_details, next_date, today_ist


class BusinessLogicTests(TestCase):
    def test_calendar_renewal(self):
        for cycle, expected in {
            'Monthly': date(2027, 2, 28),
            'Quarterly': date(2027, 4, 30),
            'Half-Yearly': date(2027, 7, 31),
            'Yearly': date(2028, 1, 31),
        }.items():
            with self.subTest(cycle=cycle):
                self.assertEqual(next_date(date(2027, 1, 31), cycle), expected)
        self.assertEqual(next_date(date(2024, 2, 29), 'Yearly'), date(2025, 2, 28))

    def test_dashboard_totals_and_window(self):
        today = today_ist()
        costs = [('Monthly', 10000), ('Yearly', 24000), ('Quarterly', 30000)]
        active = [dict(
            billing_cycle=cycle, subscription_cost=Decimal(cost), subscription_category='Other',
            subscription_status='Active', total_licenses=20, used_licenses=8,
            next_renewal_date=today + timedelta(days=offset),
        ) for offset, (cycle, cost) in zip((0, 30, 31), costs)]
        expired = {**active[0], 'subscription_status': 'Expired'}
        asset = dict(asset_category='Laptop', asset_status='Available', purchase_price=Decimal('100'),
                     warranty_expiry_date=today)
        summary, expenses, upcoming = dashboard([asset, {**asset, 'asset_status': 'Retired'}], [*active, expired])
        self.assertEqual(expenses['monthly'], '22000.00')
        self.assertEqual(expenses['annual'], '264000.00')
        self.assertEqual(expenses['monthly_unused_cost'], '13200.00')
        self.assertEqual(expenses['unused_licenses'], 36)
        self.assertEqual(upcoming, active[:2])
        self.assertEqual(summary['expiring_assets'], [asset])
        self.assertTrue(license_details(active[0])['low_utilization'])
        self.assertFalse(license_details({**active[0], 'used_licenses': 10})['low_utilization'])


class ApiValidationTests(TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_invalid_asset_rejected_before_database(self):
        result = self.client.post('/assets', json={
            'asset_code': 'A1', 'asset_name': 'Test laptop', 'asset_category': 'Laptop',
            'brand': 'Test', 'model': 'Demo', 'serial_number': 'S1',
            'purchase_date': '2026-12-01', 'purchase_price': '99.99', 'warranty_expiry_date': '2026-11-01',
        })
        self.assertEqual(result.status_code, 422)
        self.assertEqual(result.json['error']['fields'][0]['field'], 'warranty_expiry_date')

    def test_invalid_subscription_rejected_before_database(self):
        result = self.client.post('/subscriptions', json={
            'subscription_name': 'Test', 'service_provider': 'Demo', 'subscription_category': 'Other',
            'subscription_cost': '99.99', 'billing_cycle': 'Monthly', 'subscription_start_date': '2026-12-01',
            'next_renewal_date': '2027-01-01', 'total_licenses': 1, 'used_licenses': 2,
        })
        self.assertEqual(result.status_code, 422)
        self.assertEqual(result.json['error']['fields'][0]['field'], 'used_licenses')

    def test_invalid_filter_and_id(self):
        self.assertEqual(self.client.get('/assets?status=Unknown').status_code, 422)
        self.assertEqual(self.client.get('/assets/invalid').status_code, 404)
        self.assertEqual(self.client.get('/assets/-1').status_code, 422)

