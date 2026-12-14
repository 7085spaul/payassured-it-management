const app = document.querySelector('#app');
const notice = document.querySelector('#notice');
const config = fetch('/config').then(response => response.json());
let view = 0;
let noticeTimer;

const assetCategories = ['Laptop','Desktop','Mobile Phone','Monitor','Networking Equipment','Accessories','Other'];
const assetStatuses = ['Available','Assigned','Under Maintenance','Retired'];
const subscriptionCategories = ['Productivity Software','Cloud Infrastructure','Artificial Intelligence','Developer Tools','Security','Domain and Hosting','Communication','Other'];
const cycles = ['Monthly','Quarterly','Half-Yearly','Yearly'];
const subscriptionStatuses = ['Active','Expired','Cancelled'];
const employeeFields = [
  ['employee_id','Employee ID'], ['employee_name','Employee name'], ['email','Email address','email'],
  ['department','Department'], ['employment_status','Employment status',['Active','Inactive']],
];
const assetFields = [
  ['asset_code','Asset ID'], ['asset_name','Asset name'], ['asset_category','Category',assetCategories],
  ['brand','Brand'], ['model','Model'], ['serial_number','Serial number'], ['purchase_date','Purchase date','date'],
  ['purchase_price','Purchase price (INR)','money'], ['warranty_expiry_date','Warranty expiry','date'],
  ['notes','Additional notes','textarea'],
];
const subscriptionFields = [
  ['subscription_name','Subscription name'], ['service_provider','Service provider'],
  ['subscription_category','Category',subscriptionCategories], ['subscription_cost','Billing cost (INR)','money'],
  ['billing_cycle','Billing cycle',cycles], ['subscription_start_date','Start date','date'],
  ['next_renewal_date','Next renewal date','date'], ['total_licenses','Purchased licenses','positive'],
  ['used_licenses','Used licenses','count'], ['subscription_status','Status',subscriptionStatuses],
  ['auto_renewal','Auto-renewal','boolean'], ['notes','Additional notes','textarea'],
];

const escape = value => String(value ?? '').replace(/[&<>"']/g, char =>
  ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const money = value => new Intl.NumberFormat('en-IN', {
  style:'currency', currency:'INR', maximumFractionDigits:2, minimumFractionDigits:0,
}).format(value);
const date = value => value ? new Intl.DateTimeFormat('en-IN', {
  day:'numeric', month:'short', year:'numeric', timeZone:'UTC',
}).format(new Date(value + 'T00:00:00Z')) : '—';
const badge = value => '<span class="badge ' + escape(value.toLowerCase().replaceAll(' ','-')) + '">' + escape(value) + '</span>';
const link = (section, row, label) => '<a href="#/' + section + '/' + row.id + '">' + escape(label) + '</a>';

async function request(path, method = 'GET', data) {
  const {apiUrl} = await config;
  let response;
  try {
    response = await fetch(apiUrl.replace(/\/$/, '') + path, {
      method, ...(data === undefined ? {} : {
        headers:{'Content-Type':'application/json'}, body:JSON.stringify(data),
      }),
    });
  } catch {
    throw new Error('Could not connect to the API. Check that the backend is running, then retry.');
  }
  const result = await response.json();
  if (!response.ok) {
    const details = result.error?.fields?.map(issue =>
      (issue.field.replace(/^body\.?/, '').replaceAll('_',' ') + ' ' + issue.message).trim());
    throw new Error(details?.join(' ') || result.error?.message || 'Request failed (' + response.status + ').');
  }
  return result.data;
}

function flash(message) {
  clearTimeout(noticeTimer);
  notice.textContent = message;
  notice.classList.add('show');
  noticeTimer = setTimeout(() => notice.classList.remove('show'), 4000);
}

function heading(title, description, action = '') {
  return '<div class="heading"><div><h1>' + escape(title) + '</h1><p>' + escape(description) +
    '</p></div>' + action + '</div>';
}

function panel(title, content) {
  return '<section class="panel"><h2>' + escape(title) + '</h2>' + content + '</section>';
}

function table(headers, rows, empty = 'No records found.') {
  if (!rows.length) return '<div class="empty">' + escape(empty) + '</div>';
  return '<div class="table-wrap"><table><thead><tr>' + headers.map(h => '<th scope="col">' + escape(h) + '</th>').join('') +
    '</tr></thead><tbody>' + rows.map(row => '<tr>' + row.map(cell => '<td>' + cell + '</td>').join('') +
    '</tr>').join('') + '</tbody></table></div>';
}

function chart(values, format) {
  const entries = Object.entries(values).sort((a,b) => Number(b[1]) - Number(a[1]));
  const max = Math.max(1, ...entries.map(([, value]) => Number(value)));
  return entries.length ? '<div class="chart">' + entries.map(([label, value]) =>
    '<div class="bar-row"><div><span>' + escape(label) + '</span><strong>' + format(value) +
    '</strong></div><div class="track"><span style="width:' + (Number(value) / max * 100) + '%"></span></div></div>'
  ).join('') + '</div>' : '<div class="empty">No data to chart.</div>';
}

async function dashboardPage() {
  const [summary, expenses, renewals] = await Promise.all([
    request('/dashboard/summary'), request('/dashboard/expenses'), request('/dashboard/upcoming-renewals'),
  ]);
  const cards = [
    ['Total IT assets',summary.total_assets], ['Assigned assets',summary.assigned_assets],
    ['Available assets',summary.available_assets], ['Under maintenance',summary.maintenance_assets],
    ['IT asset purchase value',money(summary.purchase_value)], ['Active subscriptions',summary.active_subscriptions],
    ['Monthly subscription spend',money(expenses.monthly)], ['Annual subscription spend',money(expenses.annual)],
    ['Renewals in 30 days',summary.renewing_subscriptions], ['Warranties expiring in 30 days',summary.expiring_warranties],
    ['Unused software licenses',expenses.unused_licenses], ['Estimated monthly unused cost',money(expenses.monthly_unused_cost)],
  ];
  return heading('Technology Overview','As of ' + date(summary.as_of) + ' · Indian Standard Time') +
    '<div class="cards">' + cards.map(([label, value]) =>
      '<section class="card"><span>' + escape(label) + '</span><strong>' + escape(value) + '</strong></section>'
    ).join('') + '</div><div class="dashboard-grid">' +
    panel('Monthly expenses by category',chart(expenses.monthly_by_category,money)) +
    panel('IT assets by category',chart(summary.assets_by_category,escape)) +
    panel('Upcoming renewals',table(['Subscription','Renewal date','Billing cycle'],renewals.map(row => [
      link('subscriptions',row,row.subscription_name),date(row.next_renewal_date),escape(row.billing_cycle),
    ]),'No active subscriptions renew in the next 30 days.')) +
    panel('Upcoming warranty expiry',table(['Asset','Asset ID','Warranty expiry'],summary.expiring_assets.map(row => [
      link('assets',row,row.asset_name),escape(row.asset_code),date(row.warranty_expiry_date),
    ]),'No warranties expire in the next 30 days.')) + '</div>';
}

function options(values, selected, placeholder) {
  const items = placeholder ? [['',placeholder],...values] : values;
  return items.map(item => {
    const [key,label] = Array.isArray(item) ? item : [item,item];
    return '<option value="' + escape(key) + '"' + (String(key) === String(selected) ? ' selected' : '') + '>' + escape(label) + '</option>';
  }).join('');
}

function fields(schema, values) {
  return schema.map(([key,label,type = 'text']) => {
    const value = values[key] ?? '';
    let control;
    if (Array.isArray(type) || type === 'boolean') {
      control = '<select required name="' + key + '">' + options(
        type === 'boolean' ? [['false','No'],['true','Yes']] : type, value
      ) + '</select>';
    } else if (type === 'textarea') {
      control = '<textarea name="' + key + '" rows="3" maxlength="5000">' + escape(value) + '</textarea>';
    } else {
      const constraints = {
        money:'type="number" min="0.01" max="999999999999.99" step="0.01"',
        positive:'type="number" min="1" max="2147483647" step="1"',
        count:'type="number" min="0" max="2147483647" step="1"',
      };
      const limit = key === 'email' ? 254 : ['employee_id','asset_code'].includes(key) ? 80 :
        ['employee_name','asset_name','subscription_name'].includes(key) ? 200 : 120;
      control = '<input required name="' + key + '" value="' + escape(value) + '" ' +
        (constraints[type] || ('type="' + type + '" maxlength="' + limit + '"')) + '>';
    }
    return '<label class="' + (type === 'textarea' ? 'full' : '') + '">' + escape(label) + control + '</label>';
  }).join('');
}

function editForm(schema, values, caption) {
  return '<form id="edit" class="form-grid">' + fields(schema, values) +
    '<div class="full form-actions"><button type="submit">' + escape(caption) +
    '</button><p class="form-error" role="alert"></p></div></form>';
}

function busy(form, handler) {
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const button = form.querySelector('button');
    const error = form.querySelector('.form-error');
    button.disabled = true;
    error.textContent = '';
    try {
      await handler(new FormData(form));
    } catch (failure) {
      error.textContent = failure.message;
    } finally {
      button.disabled = false;
    }
  });
}

function formValues(form, schema) {
  return Object.fromEntries(schema.map(([key,,type]) => {
    const value = form.get(key);
    if (type === 'boolean') return [key,value === 'true'];
    if (type === 'positive' || type === 'count') return [key,Number(value)];
    return [key,value.trim()];
  }));
}

function verify(values) {
  if (values.warranty_expiry_date < values.purchase_date) throw new Error('Warranty expiry must be on or after purchase date.');
  if (values.next_renewal_date < values.subscription_start_date) throw new Error('Renewal date must be on or after start date.');
  if (values.used_licenses > values.total_licenses) throw new Error('Used licenses cannot exceed purchased licenses.');
}

function filterSelect(filters, key, label, values, placeholder) {
  return '<label>' + label + '<select name="' + key + '">' + options(values, filters.get(key) || '', placeholder) + '</select></label>';
}

function filtersForm(section, controls) {
  return '<form class="filters" id="filters">' + controls +
    '<button type="submit">Apply</button><a class="muted-link" href="#/' + section + '">Reset</a></form>';
}

const assetTable = rows => table(['Asset ID','Asset name','Category','Brand','Purchase price','Assigned employee','Warranty expiry','Status'],
  rows.map(row => [link('assets',row,row.asset_code),escape(row.asset_name),escape(row.asset_category),escape(row.brand),
    money(row.purchase_price),escape(row.assigned_employee || '—'),date(row.warranty_expiry_date),badge(row.asset_status)]));
const subscriptionTable = rows => table(['Subscription','Provider','Category','Billing cost','Cycle','Renewal date','Utilization','Status'],
  rows.map(row => [link('subscriptions',row,row.subscription_name),escape(row.service_provider),escape(row.subscription_category),
    money(row.subscription_cost),escape(row.billing_cycle),date(row.next_renewal_date),utilization(row),badge(row.subscription_status)]));

function utilization(row) {
  return '<span class="' + (row.low_utilization ? 'low' : '') + '">' +
    Number(row.utilization).toLocaleString('en-IN') + '%</span><small class="cell-note">' +
    row.used_licenses + ' / ' + row.total_licenses + ' used</small>';
}

async function listPage(section, filters) {
  const isAssets = section === 'assets';
  const [rows, employees] = await Promise.all([
    request('/' + section + '?' + filters), isAssets ? request('/employees') : [],
  ]);
  let controls = '<label class="search">Search<input name="search" placeholder="' +
    (isAssets ? 'Name, asset ID or serial number' : 'Name or provider') + '" value="' + escape(filters.get('search')) + '"></label>';
  if (isAssets) {
    controls += filterSelect(filters,'category','Category',assetCategories,'All categories') +
      filterSelect(filters,'status','Status',assetStatuses,'All statuses') +
      filterSelect(filters,'assigned_employee_id','Assigned employee',employees.map(row => [row.id,row.employee_name]),'All employees') +
      filterSelect(filters,'sort','Sort by',[
        ['purchase_price','Price: low to high'],['-purchase_price','Price: high to low'],
        ['purchase_date','Purchase: oldest first'],['-purchase_date','Purchase: newest first'],
      ],'Asset ID');
  } else {
    controls += filterSelect(filters,'status','Status',subscriptionStatuses,'All statuses') +
      filterSelect(filters,'billing_cycle','Billing cycle',cycles,'All cycles');
  }
  const title = isAssets ? 'IT Assets' : 'Subscriptions';
  const action = isAssets ? 'Register asset' : 'Add subscription';
  return heading(title,isAssets ? 'Manage inventory, warranties and employee assignments.' :
    'Track recurring costs, license usage and upcoming renewals.',
    '<a class="button" href="#/' + section + '/new">+ ' + action + '</a>') +
    '<div class="panel list-panel">' + filtersForm(section,controls) +
    '<div class="record-count">' + rows.length + ' ' + (rows.length === 1 ? 'record' : 'records') + '</div>' +
    (isAssets ? assetTable(rows) : subscriptionTable(rows)) + '</div>';
}

async function employeesPage(id, filters) {
  const [all, profile] = await Promise.all([request('/employees'), id ? request('/employees/' + id) : null]);
  const departments = [...new Set(all.map(row => row.department))].sort();
  const department = filters.get('department');
  const rows = department ? await request('/employees?' + new URLSearchParams({department})) : all;
  const directory = panel('Employee directory',filtersForm('employees',
    filterSelect(filters,'department','Department',departments,'All departments')) +
    table(['Employee','Employee ID','Department','Email','Status'], rows.map(row => [
      link('employees',row,row.employee_name),escape(row.employee_id),escape(row.department),escape(row.email),badge(row.employment_status),
    ])));
  const form = panel(profile ? 'Edit employee' : 'Add employee',
    editForm(employeeFields,profile || {employment_status:'Active'},profile ? 'Save changes' : 'Add employee'));
  const assigned = profile ? panel('Assigned assets',assetTable(profile.assigned_assets)) : '';
  return {
    html:heading(profile ? profile.employee_name : 'Employees','Manage employee details and view assigned equipment.',
      profile ? '<a class="button secondary" href="#/employees">Back to employees</a>' : '') + directory + form + assigned,
    bind() {
      busy(document.querySelector('#edit'),async data => {
        const row = await request('/employees' + (id ? '/' + id : ''),id ? 'PATCH' : 'POST',formValues(data,employeeFields));
        flash(id ? 'Employee updated.' : 'Employee added.');
        if (id) await render();
        else location.hash = '#/employees/' + row.id;
      });
    },
  };
}

async function detailPage(section, id) {
  const isAssets = section === 'assets';
  const isNew = id === 'new';
  const [row, employees] = await Promise.all([
    isNew ? {} : request('/' + section + '/' + id),
    isAssets && !isNew ? request('/employees') : [],
  ]);
  const schema = isAssets ? [...assetFields] : subscriptionFields;
  let context = '';
  let action = '';
  if (isAssets && !isNew) {
    const allowedStatuses = row.asset_status === 'Assigned' ? ['Assigned'] : assetStatuses.filter(value => value !== 'Assigned');
    schema.splice(-1,0,['asset_status','Status',allowedStatuses]);
    if (row.asset_status === 'Assigned') {
      context = 'Assigned to ' + row.assigned_employee;
      action = '<button type="submit" class="secondary">Unassign asset</button>';
    } else if (row.asset_status === 'Available') {
      const active = employees.filter(employee => employee.employment_status === 'Active');
      context = 'Available for assignment';
      action = active.length ? '<label>Active employee<select name="employee" required>' +
        options(active.map(employee => [employee.id,employee.employee_name + ' · ' + employee.employee_id]),'','Select an employee') +
        '</select></label><button type="submit">Assign asset</button>' : '<p>No active employees available.</p>';
    } else {
      context = row.asset_status;
    }
  }
  if (!isAssets && !isNew) {
    context = 'License utilization';
    action = utilization(row) + '<div class="renewal"><p>Next renewal <strong>' + date(row.next_renewal_date) +
      '</strong></p>' + (row.subscription_status === 'Active' ? '<button type="submit">Renew subscription</button>' : '') + '</div>';
  }
  const title = isNew ? (isAssets ? 'Register IT asset' : 'Add subscription') :
    (isAssets ? row.asset_name : row.subscription_name);
  const description = isNew ? 'Enter the details below.' :
    (isAssets ? row.asset_code + ' · ' + row.asset_status : row.service_provider + ' · ' + row.subscription_status);
  return {
    html: heading(title,description,'<a class="button secondary" href="#/' + section + '">Back to ' +
      (isAssets ? 'IT assets' : 'subscriptions') + '</a>') +
      (context ? panel(isAssets ? 'Asset assignment' : context,
        (isAssets ? '<p class="assignment-status">' + escape(context) + '</p>' : '') +
        '<form id="record-action" class="record-action">' + action + '<p class="form-error" role="alert"></p></form>') : '') +
      panel(isAssets ? 'Asset details' : 'Subscription details',
        editForm(schema,{subscription_status:'Active',auto_renewal:false,used_licenses:0,...row},
          isNew ? (isAssets ? 'Register asset' : 'Add subscription') : 'Save changes')),
    bind() {
      busy(document.querySelector('#edit'),async data => {
        const values = formValues(data,schema);
        verify(values);
        const saved = await request('/' + section + (isNew ? '' : '/' + id),isNew ? 'POST' : 'PATCH',values);
        flash(isNew ? 'Record created.' : 'Changes saved.');
        if (isNew) location.hash = '#/' + section + '/' + saved.id;
        else await render();
      });
      const form = document.querySelector('#record-action');
      if (!form?.querySelector('button')) return;
      busy(form,async data => {
        const operation = isAssets ? (row.asset_status === 'Assigned' ? 'unassign' : 'assign') : 'renew';
        const values = operation === 'assign' ? {employee_id:Number(data.get('employee'))} : undefined;
        await request('/' + section + '/' + id + '/' + operation,'POST',values);
        flash({assign:'Asset assigned.',unassign:'Asset unassigned.',renew:'Subscription renewed.'}[operation]);
        await render();
      });
    },
  };
}

async function render() {
  const current = ++view;
  const [path, query] = location.hash.slice(1).split('?');
  const [section = 'dashboard',id] = path.split('/').filter(Boolean);
  const filters = new URLSearchParams(query);
  for (const nav of document.querySelectorAll('[data-nav]')) {
    if (nav.dataset.nav === section) nav.setAttribute('aria-current','page');
    else nav.removeAttribute('aria-current');
  }
  app.innerHTML = '<div class="loading" role="status">Loading…</div>';
  try {
    let page;
    if (section === 'dashboard') page = await dashboardPage();
    else if (section === 'employees') page = await employeesPage(id,filters);
    else if (['assets','subscriptions'].includes(section)) page = id ? await detailPage(section,id) : await listPage(section,filters);
    else throw new Error('Page not found.');
    if (current !== view) return;
    app.innerHTML = typeof page === 'string' ? page : page.html;
    page.bind?.();
    document.querySelector('#filters')?.addEventListener('submit', event => {
      event.preventDefault();
      const query = new URLSearchParams([...new FormData(event.currentTarget)].filter(([,value]) => value !== ''));
      const hash = '#/' + section + (query.size ? '?' + query : '');
      if (location.hash === hash) render();
      else location.hash = hash;
    });
  } catch (error) {
    if (current !== view) return;
    app.innerHTML = '<div class="panel"><h1>Could not load this page</h1><p role="alert">' +
      escape(error.message) + '</p><button id="retry">Retry</button></div>';
    document.querySelector('#retry').onclick = render;
  }
}

window.addEventListener('hashchange',render);
render();

