export type UserRole = "ADMIN" | "SALESPERSON";

export interface User {
  user_id: number;
  name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface RegisterRequest {
  name: string;
  email: string;
  password: string;
  role: UserRole;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Retailer {
  retailer_id: number;
  business_name: string;
  contact_person: string;
  phone: string;
  address: string;
  assigned_salesperson_id: number | null;
  assigned_salesperson_name: string | null;
  credit_limit: string;
  current_balance: string;
}

export interface RetailerPayload {
  business_name: string;
  contact_person: string;
  phone: string;
  address: string;
  assigned_salesperson_id: number | null;
  credit_limit: number;
}

export interface Product {
  product_id: number;
  sku: string;
  name: string;
  category: string;
  unit_price: string;
  stock_quantity: number;
  reorder_threshold: number;
  is_low_stock: boolean;
}

export interface ProductPayload {
  sku: string;
  name: string;
  category: string;
  unit_price: number;
  stock_quantity: number;
  reorder_threshold: number;
}

export interface Salesperson {
  user_id: number;
  name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  assigned_retailer_count: number;
}

export interface SalesActivity {
  activity_id: number;
  salesperson_id: number;
  salesperson_name: string | null;
  retailer_id: number;
  retailer_name: string | null;
  visit_date: string;
  notes: string;
  outcome: string;
}

export interface ActivityPayload {
  retailer_id: number;
  notes: string;
  outcome: string;
}

export type OrderStatus =
  | "PENDING"
  | "CONFIRMED"
  | "DISPATCHED"
  | "DELIVERED"
  | "CANCELLED";

export interface OrderItem {
  item_id: number;
  product_id: number;
  product_sku: string | null;
  product_name: string | null;
  quantity: number;
  unit_price: string;
  subtotal: string;
}

export interface Order {
  order_id: number;
  retailer_id: number;
  retailer_name: string | null;
  salesperson_id: number;
  salesperson_name: string | null;
  order_date: string;
  status: OrderStatus;
  total_amount: string;
  items: OrderItem[];
}

export interface OrderCreatePayload {
  retailer_id: number;
  items: { product_id: number; quantity: number }[];
  confirm_immediately?: boolean;
}

export type PaymentStatus = "UNPAID" | "PARTIAL" | "PAID" | "OVERDUE";
export type PaymentMode = "CASH" | "UPI" | "BANK_TRANSFER" | "CHEQUE";

export interface Payment {
  payment_id: number;
  invoice_id: number;
  retailer_id: number;
  retailer_name: string | null;
  payment_date: string;
  amount_paid: string;
  payment_mode: PaymentMode;
  recorded_by: number;
  recorded_by_name: string | null;
}

export interface PaymentCreatePayload {
  invoice_id: number;
  amount_paid: number;
  payment_mode: PaymentMode;
}

export interface Invoice {
  invoice_id: number;
  order_id: number;
  retailer_id: number;
  retailer_name: string | null;
  invoice_date: string;
  due_date: string;
  total_amount: string;
  paid_amount: string;
  outstanding_amount: string;
  payment_status: PaymentStatus;
}

export interface InvoiceDetail extends Invoice {
  retailer_contact: string | null;
  retailer_phone: string | null;
  retailer_address: string | null;
  items: OrderItem[];
  payments: Payment[];
}

export interface OverdueInvoiceItem {
  invoice_id: number;
  order_id: number;
  retailer_id: number;
  retailer_name: string;
  retailer_phone: string | null;
  invoice_date: string;
  due_date: string;
  total_amount: string;
  paid_amount: string;
  outstanding_amount: string;
  payment_status: PaymentStatus;
  days_past_due: number;
  aging_bucket: string;
}

export interface AgingBucketSummary {
  bucket: string;
  count: number;
  total_outstanding: string;
}

export interface OverdueCollectionsResponse {
  total_overdue_amount: string;
  total_overdue_count: number;
  buckets: AgingBucketSummary[];
  items: OverdueInvoiceItem[];
}

export interface SalesTrendPoint {
  month: string;
  total_sales: string;
  order_count: number;
}

export interface AnalyticsSummary {
  total_sales: string;
  total_outstanding: string;
  overdue_amount: string;
  low_stock_count: number;
  total_orders: number;
  active_retailers: number;
  sales_trend: SalesTrendPoint[];
  daily_sales_trend?: SalesTrendPoint[];
}

export interface PaymentRiskItem {
  retailer_id: number;
  business_name: string;
  credit_limit: string;
  current_balance: string;
  credit_utilization_ratio: number;
  avg_days_past_due: number;
  overdue_invoice_count: number;
  risk_score: number;
  risk_tier: "HIGH" | "MEDIUM" | "LOW";
}

export interface DemandForecastItem {
  product_id: number;
  sku: string;
  name: string;
  category: string;
  stock_quantity: number;
  reorder_threshold: number;
  avg_daily_demand: number;
  projected_14d_demand: number;
  days_until_stockout: number | null;
  stockout_risk: "CRITICAL" | "WARNING" | "HEALTHY";
}



