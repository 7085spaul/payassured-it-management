CREATE TABLE IF NOT EXISTS employees (
 id integer AUTO_INCREMENT PRIMARY KEY,
 employee_id varchar(80) NOT NULL UNIQUE,
 employee_name varchar(200) NOT NULL,
 email varchar(254) NOT NULL UNIQUE CHECK (email = lower(email)),
 department varchar(120) NOT NULL,
 employment_status varchar(40) NOT NULL DEFAULT 'Active' CHECK (employment_status IN ('Active','Inactive')),
 INDEX employees_department_idx (department),
 created_at timestamp NOT NULL DEFAULT now(),
 updated_at timestamp NOT NULL DEFAULT now()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_ci;
CREATE TABLE IF NOT EXISTS assets (
 id integer AUTO_INCREMENT PRIMARY KEY,
 asset_code varchar(80) NOT NULL UNIQUE,
 asset_name varchar(200) NOT NULL,
 asset_category varchar(40) NOT NULL CHECK (asset_category IN ('Laptop','Desktop','Mobile Phone','Monitor','Networking Equipment','Accessories','Other')),
 brand varchar(120) NOT NULL,
 model varchar(120) NOT NULL,
 serial_number varchar(120) NOT NULL,
 purchase_date date NOT NULL,
 purchase_price numeric(14,2) NOT NULL CHECK (purchase_price > 0),
 warranty_expiry_date date NOT NULL, CHECK (warranty_expiry_date >= purchase_date),
 asset_status varchar(40) NOT NULL DEFAULT 'Available' CHECK (asset_status IN ('Available','Assigned','Under Maintenance','Retired')),
 assigned_employee_id integer,
 FOREIGN KEY (assigned_employee_id) REFERENCES employees(id),
 notes varchar(5000) NOT NULL DEFAULT '',
 created_at timestamp NOT NULL DEFAULT now(),
 updated_at timestamp NOT NULL DEFAULT now(),
 INDEX assets_category_idx (asset_category),
 INDEX assets_status_idx (asset_status),
 INDEX assets_employee_idx (assigned_employee_id),
 INDEX assets_warranty_idx (warranty_expiry_date),
 CHECK ((asset_status = 'Assigned') = (assigned_employee_id IS NOT NULL))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_ci;
CREATE TABLE IF NOT EXISTS subscriptions (
 id integer AUTO_INCREMENT PRIMARY KEY,
 subscription_name varchar(200) NOT NULL,
 service_provider varchar(120) NOT NULL,
 subscription_category varchar(40) NOT NULL CHECK (subscription_category IN ('Productivity Software','Cloud Infrastructure','Artificial Intelligence','Developer Tools','Security','Domain and Hosting','Communication','Other')),
 subscription_cost numeric(14,2) NOT NULL CHECK (subscription_cost > 0),
 billing_cycle varchar(40) NOT NULL CHECK (billing_cycle IN ('Monthly','Quarterly','Half-Yearly','Yearly')),
 subscription_start_date date NOT NULL,
 next_renewal_date date NOT NULL, CHECK (next_renewal_date >= subscription_start_date),
 total_licenses integer NOT NULL CHECK (total_licenses > 0),
 used_licenses integer NOT NULL, CHECK (used_licenses BETWEEN 0 AND total_licenses),
 subscription_status varchar(40) NOT NULL DEFAULT 'Active' CHECK (subscription_status IN ('Active','Expired','Cancelled')),
 auto_renewal boolean NOT NULL DEFAULT false,
 INDEX subscriptions_filter_idx (subscription_status,billing_cycle),
 INDEX subscriptions_renewal_idx (next_renewal_date),
 notes varchar(5000) NOT NULL DEFAULT '',
 created_at timestamp NOT NULL DEFAULT now(),
 updated_at timestamp NOT NULL DEFAULT now()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_ci;


