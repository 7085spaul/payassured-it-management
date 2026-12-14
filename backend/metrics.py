from calendar import monthrange
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

MONTHS = {'Monthly': 1, 'Quarterly': 3, 'Half-Yearly': 6, 'Yearly': 12}


def today_ist():
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).date()


def next_date(current, cycle):
    year, month = divmod(current.year * 12 + current.month - 1 + MONTHS[cycle], 12)
    month += 1
    return current.replace(year=year, month=month, day=min(current.day, monthrange(year, month)[1]))


def rounded(value):
    return str(Decimal(value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def license_details(row):
    unused = row['total_licenses'] - row['used_licenses']
    return {
        'unused_licenses': unused,
        'utilization': rounded(Decimal(row['used_licenses']) * 100 / row['total_licenses']),
        'low_utilization': 2 * row['used_licenses'] < row['total_licenses'],
    }


def dashboard(assets, subscriptions):
    today = today_ist()
    cutoff = today + timedelta(days=30)
    active = [row for row in subscriptions if row['subscription_status'] == 'Active']
    renewals = sorted(
        (row for row in active if today <= row['next_renewal_date'] <= cutoff),
        key=lambda row: row['next_renewal_date'],
    )
    warranties = sorted(
        (row for row in assets if row['asset_status'] != 'Retired'
         and today <= row['warranty_expiry_date'] <= cutoff),
        key=lambda row: row['warranty_expiry_date'],
    )
    annual_by_category = defaultdict(Decimal)
    annual = Decimal(0)
    unused_count = 0
    unused_cost = Decimal(0)
    for row in active:
        yearly = row['subscription_cost'] * (12 // MONTHS[row['billing_cycle']])
        unused = row['total_licenses'] - row['used_licenses']
        annual += yearly
        annual_by_category[row['subscription_category']] += yearly
        unused_count += unused
        unused_cost += yearly * unused / (12 * row['total_licenses'])
    statuses = Counter(row['asset_status'] for row in assets)
    expenses = {
        'monthly': rounded(annual / 12),
        'annual': rounded(annual),
        'unused_licenses': unused_count,
        'monthly_unused_cost': rounded(unused_cost),
        'monthly_by_category': {key: rounded(value / 12) for key, value in annual_by_category.items()},
    }
    summary = {
        'total_assets': len(assets),
        'assigned_assets': statuses['Assigned'],
        'available_assets': statuses['Available'],
        'maintenance_assets': statuses['Under Maintenance'],
        'purchase_value': rounded(sum(row['purchase_price'] for row in assets)),
        'active_subscriptions': len(active),
        'renewing_subscriptions': len(renewals),
        'expiring_warranties': len(warranties),
        'assets_by_category': dict(Counter(row['asset_category'] for row in assets)),
        'expiring_assets': warranties,
        'as_of': today,
        **expenses,
    }
    return summary, expenses, renewals


