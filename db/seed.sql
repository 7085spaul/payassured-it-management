START TRANSACTION;
INSERT INTO employees (employee_id,employee_name,email,department,employment_status) VALUES
('EMP-001','Asha Rao','asha@example.com','Engineering','Active'),
('EMP-002','Kiran Das','kiran@example.com','Operations','Active'),
('EMP-003','Meera Shah','meera@example.com','Finance','Active'),
('EMP-004','Arjun Nair','arjun@example.com','Engineering','Active'),
('EMP-005','Nila Sen','nila@example.com','People','Inactive')
ON DUPLICATE KEY UPDATE employee_id=employees.employee_id;

INSERT INTO assets (asset_code,asset_name,asset_category,brand,model,serial_number,purchase_date,purchase_price,warranty_expiry_date,asset_status,assigned_employee_id,notes)
SELECT code,name,category,brand,model,CONCAT('DEMO-', code), DATE_SUB(today, INTERVAL 330 DAY),price,DATE_ADD(today, INTERVAL days DAY),status,e.id,notes
FROM (
 SELECT 'IT-001' AS code, 'ThinkPad T14' AS name, 'Laptop' AS category, 'Lenovo' AS brand, 'T14 Gen 5' AS model, 84990 AS price, 12 AS days, 'Assigned' AS status, 'EMP-001' AS employee, 'Issued with USB-C charger.' AS notes
 UNION ALL
 SELECT 'IT-002', 'MacBook Air', 'Laptop', 'Apple', 'M3 13-inch', 109900, 120, 'Assigned', 'EMP-004', 'Engineering loan pool.'
 UNION ALL
 SELECT 'IT-003', 'UltraSharp 27', 'Monitor', 'Dell', 'U2724D', 28900, 23, 'Available', NULL, 'Stored in Bengaluru office.'
 UNION ALL
 SELECT 'IT-004', 'OptiPlex Desktop', 'Desktop', 'Dell', '7020', 68900, 250, 'Available', NULL, ''
 UNION ALL
 SELECT 'IT-005', 'Galaxy A55', 'Mobile Phone', 'Samsung', 'A55', 32999, 28, 'Assigned', 'EMP-002', 'Operations test device.'
 UNION ALL
 SELECT 'IT-006', 'Office Switch', 'Networking Equipment', 'Cisco', 'CBS350', 41900, 85, 'Under Maintenance', NULL, 'Awaiting replacement fan.'
 UNION ALL
 SELECT 'IT-007', 'USB-C Dock', 'Accessories', 'Anker', '577', 12499, 200, 'Available', NULL, ''
 UNION ALL
 SELECT 'IT-008', 'Legacy Monitor', 'Monitor', 'LG', '24MP', 8900, 3, 'Retired', NULL, 'Marked for recycling.'
 UNION ALL
 SELECT 'IT-009', 'Conference Speaker', 'Other', 'Jabra', 'Speak 750', 16900, 70, 'Available', NULL, ''
 UNION ALL
 SELECT 'IT-010', 'EliteBook 840', 'Laptop', 'HP', '840 G10', 78900, 105, 'Under Maintenance', NULL, 'Battery diagnostics in progress.'
) AS v
CROSS JOIN (SELECT DATE(UTC_TIMESTAMP() + INTERVAL 330 MINUTE) AS today) d
LEFT JOIN employees e ON e.employee_id=v.employee
WHERE TRUE
ON DUPLICATE KEY UPDATE asset_code=assets.asset_code;

INSERT INTO subscriptions (subscription_name,service_provider,subscription_category,subscription_cost,billing_cycle,subscription_start_date,next_renewal_date,total_licenses,used_licenses,subscription_status,auto_renewal,notes)
SELECT name,provider,category,cost,cycle,DATE_SUB(today, INTERVAL 320 DAY),DATE_ADD(today, INTERVAL days DAY),licenses,used,status,auto,notes
FROM (
 SELECT 'Google Workspace' AS name, 'Google' AS provider, 'Productivity Software' AS category, 10000 AS cost, 'Monthly' AS cycle, 5 AS days, 25 AS licenses, 21 AS used, 'Active' AS status, true AS auto, 'Company email and shared drives.' AS notes
 UNION ALL
 SELECT 'GitHub Team', 'GitHub', 'Developer Tools', 24000, 'Yearly', 20, 20, 8, 'Active', true, 'Review spare seats before renewal.'
 UNION ALL
 SELECT 'Cloud Hosting', 'AWS', 'Cloud Infrastructure', 30000, 'Quarterly', 48, 10, 9, 'Active', true, 'Production and staging environments.'
 UNION ALL
 SELECT 'AI API Workspace', 'OpenAI', 'Artificial Intelligence', 12000, 'Monthly', 10, 10, 6, 'Active', false, 'Internal experimentation.'
 UNION ALL
 SELECT 'Endpoint Security', 'Sophos', 'Security', 36000, 'Half-Yearly', 65, 30, 25, 'Active', true, ''
 UNION ALL
 SELECT 'Company Domains', 'Namecheap', 'Domain and Hosting', 6000, 'Yearly', 27, 5, 5, 'Active', false, ''
 UNION ALL
 SELECT 'Team Calling', 'Zoom', 'Communication', 8000, 'Monthly', -15, 15, 1, 'Expired', false, ''
 UNION ALL
 SELECT 'Legacy Roadmaps', 'Atlassian', 'Other', 9000, 'Quarterly', 9, 15, 2, 'Cancelled', false, ''
) AS v
CROSS JOIN (SELECT DATE(UTC_TIMESTAMP() + INTERVAL 330 MINUTE) AS today) d
WHERE NOT EXISTS (SELECT 1 FROM subscriptions s WHERE s.subscription_name=v.name AND s.service_provider=v.provider);
COMMIT;


