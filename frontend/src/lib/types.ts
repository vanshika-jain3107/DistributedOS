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

