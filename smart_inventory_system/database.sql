-- ============================================================================
-- Smart Inventory & Sales Management System
-- Database Schema (MySQL 8.0+)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS inventory_system
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE inventory_system;

-- ----------------------------------------------------------------------------
-- 1. Users Table (Authentication & Audit Tracking)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role ENUM('admin', 'staff') NOT NULL DEFAULT 'staff',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_username (username)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 2. Categories Table
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_categories_name (name)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 3. Products Table
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sku VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    category_id INT NOT NULL,
    purchase_price DECIMAL(12, 2) NOT NULL,
    selling_price DECIMAL(12, 2) NOT NULL,
    stock_quantity INT NOT NULL DEFAULT 0,
    min_stock_alert INT NOT NULL DEFAULT 5,
    description TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_products_category
        FOREIGN KEY (category_id) REFERENCES categories(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT chk_products_purchase_price CHECK (purchase_price >= 0),
    CONSTRAINT chk_products_selling_price CHECK (selling_price >= 0),
    CONSTRAINT chk_products_stock_non_negative CHECK (stock_quantity >= 0),
    CONSTRAINT chk_products_min_stock CHECK (min_stock_alert >= 0),
    INDEX idx_products_name (name),
    INDEX idx_products_sku (sku),
    INDEX idx_products_category (category_id),
    INDEX idx_products_stock (stock_quantity, min_stock_alert)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 4. Customers Table
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS customers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    phone VARCHAR(30) NOT NULL UNIQUE,
    email VARCHAR(120) NULL UNIQUE,
    address VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_customers_name (full_name),
    INDEX idx_customers_phone (phone)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 5. Suppliers Table
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suppliers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    company_name VARCHAR(150) NOT NULL UNIQUE,
    contact_person VARCHAR(120) NOT NULL,
    phone VARCHAR(30) NOT NULL,
    email VARCHAR(120) NULL,
    address VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_suppliers_company (company_name),
    INDEX idx_suppliers_phone (phone)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 6. Sales Table (Invoice Header)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sales (
    id INT AUTO_INCREMENT PRIMARY KEY,
    invoice_number VARCHAR(50) NOT NULL UNIQUE,
    customer_id INT NOT NULL,
    user_id INT NULL,
    sale_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    subtotal DECIMAL(12, 2) NOT NULL,
    discount DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    grand_total DECIMAL(12, 2) NOT NULL,
    notes VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_sales_customer
        FOREIGN KEY (customer_id) REFERENCES customers(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT fk_sales_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON UPDATE CASCADE
        ON DELETE SET NULL,
    CONSTRAINT chk_sales_subtotal CHECK (subtotal >= 0),
    CONSTRAINT chk_sales_discount CHECK (discount >= 0),
    CONSTRAINT chk_sales_grand_total CHECK (grand_total >= 0),
    INDEX idx_sales_invoice (invoice_number),
    INDEX idx_sales_date (sale_date),
    INDEX idx_sales_customer (customer_id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 7. Sale Items Table (Invoice Line Items)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sale_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sale_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(12, 2) NOT NULL,
    unit_cost DECIMAL(12, 2) NOT NULL,
    line_total DECIMAL(12, 2) NOT NULL,
    CONSTRAINT fk_sale_items_sale
        FOREIGN KEY (sale_id) REFERENCES sales(id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_sale_items_product
        FOREIGN KEY (product_id) REFERENCES products(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT chk_sale_items_qty CHECK (quantity > 0),
    CONSTRAINT chk_sale_items_price CHECK (unit_price >= 0),
    CONSTRAINT chk_sale_items_cost CHECK (unit_cost >= 0),
    CONSTRAINT chk_sale_items_total CHECK (line_total >= 0),
    INDEX idx_sale_items_sale (sale_id),
    INDEX idx_sale_items_product (product_id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 8. Purchases Table (Stock-In Header)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS purchases (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reference_number VARCHAR(50) NOT NULL UNIQUE,
    supplier_id INT NOT NULL,
    user_id INT NULL,
    purchase_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    total_amount DECIMAL(12, 2) NOT NULL,
    notes VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_purchases_supplier
        FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT fk_purchases_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON UPDATE CASCADE
        ON DELETE SET NULL,
    CONSTRAINT chk_purchases_total CHECK (total_amount >= 0),
    INDEX idx_purchases_ref (reference_number),
    INDEX idx_purchases_date (purchase_date),
    INDEX idx_purchases_supplier (supplier_id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 9. Purchase Items Table (Stock-In Line Items)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS purchase_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    purchase_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    unit_cost DECIMAL(12, 2) NOT NULL,
    line_total DECIMAL(12, 2) NOT NULL,
    CONSTRAINT fk_purchase_items_purchase
        FOREIGN KEY (purchase_id) REFERENCES purchases(id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_purchase_items_product
        FOREIGN KEY (product_id) REFERENCES products(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT chk_purchase_items_qty CHECK (quantity > 0),
    CONSTRAINT chk_purchase_items_cost CHECK (unit_cost >= 0),
    CONSTRAINT chk_purchase_items_total CHECK (line_total >= 0),
    INDEX idx_purchase_items_purchase (purchase_id),
    INDEX idx_purchase_items_product (product_id)
) ENGINE=InnoDB;

-- ============================================================================
-- Seed Data (Safe to run multiple times with INSERT IGNORE)
-- Default Admin Login: admin / admin123
-- Password hash is PBKDF2-HMAC-SHA256 matching utils/security.py
-- ============================================================================

INSERT IGNORE INTO users (id, username, password_hash, full_name, role) VALUES
(1, 'admin', 'pbkdf2_sha256$120000$736d617274696e76$4c4b847c2bc2febd3fc53997988a63bf86233fa12deda7aa640efaefe159b56a', 'System Administrator', 'admin');

INSERT IGNORE INTO categories (id, name, description) VALUES
(1, 'Electronics', 'Computers, accessories, and electronic devices'),
(2, 'Office Supplies', 'Paper, stationery, and desk essentials'),
(3, 'Networking', 'Routers, switches, and network cables'),
(4, 'Storage & Media', 'SSDs, hard drives, and USB flash drives');

INSERT IGNORE INTO products (id, sku, name, category_id, purchase_price, selling_price, stock_quantity, min_stock_alert, description) VALUES
(1, 'ELEC-1001', 'Wireless Optical Mouse', 1, 12.50, 22.99, 45, 10, 'Ergonomic 2.4GHz wireless mouse'),
(2, 'ELEC-1002', 'Mechanical Keyboard RGB', 1, 38.00, 65.00, 18, 5, 'Compact 87-key mechanical keyboard'),
(3, 'OFFC-2001', 'A4 Copy Paper (500 Sheets)', 2, 4.20, 7.50, 80, 15, '80gsm bright white printer paper'),
(4, 'NETW-3001', 'Gigabit 8-Port Switch', 3, 21.00, 36.00, 4, 5, 'Unmanaged desktop gigabit Ethernet switch'),
(5, 'STOR-4001', '1TB NVMe M.2 SSD', 4, 54.00, 89.99, 12, 4, 'PCIe Gen4 high-speed solid state drive');

INSERT IGNORE INTO customers (id, full_name, phone, email, address) VALUES
(1, 'Walk-in Customer', '000-000-0000', 'walkin@example.com', 'Counter Sale'),
(2, 'Ayesha Khan', '+92-300-1112233', 'ayesha.khan@example.com', '14-B Gulberg III, Lahore'),
(3, 'Bilal Ahmed', '+92-321-4445566', 'bilal.ahmed@example.com', 'House 22, F-8/2, Islamabad');

INSERT IGNORE INTO suppliers (id, company_name, contact_person, phone, email, address) VALUES
(1, 'TechSource Distributors', 'Kamran Malik', '+92-42-35761234', 'orders@techsource.example.com', 'Hall Road, Lahore'),
(2, 'Prime Office World', 'Sana Tariq', '+92-51-2829876', 'sales@primeoffice.example.com', 'Blue Area, Islamabad');
