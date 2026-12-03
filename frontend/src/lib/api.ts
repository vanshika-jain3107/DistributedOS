import type {
  ActivityPayload,
  AnalyticsSummary,
  DemandForecastItem,
  Invoice,
  InvoiceDetail,
  LoginRequest,
  Order,
  OrderCreatePayload,
  OrderStatus,
  OverdueCollectionsResponse,
  Payment,
  PaymentCreatePayload,
  PaymentRiskItem,
  PaymentStatus,
  Product,
  ProductPayload,
  RegisterRequest,
  Retailer,
  RetailerPayload,
  SalesActivity,
  Salesperson,
  TokenResponse,
  User,
} from "./types";

function getApiBaseUrl(): string {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL;
  if (!baseUrl) {
    throw new Error("NEXT_PUBLIC_API_URL is not configured in .env.local");
  }
  return baseUrl.replace(/\/+$/, "");
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null,
): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let message = `Request failed with status ${response.status}`;
    try {
      const errorBody = (await response.json()) as { detail?: string };
      if (errorBody.detail) {
        message = errorBody.detail;
      }
    } catch {
      // Ignore JSON parse error and keep status message
    }
    throw new Error(message);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export function registerUser(payload: RegisterRequest): Promise<TokenResponse> {
  return request<TokenResponse>("/api/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function loginUser(payload: LoginRequest): Promise<TokenResponse> {
  return request<TokenResponse>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchCurrentUser(token: string): Promise<User> {
  return request<User>("/api/auth/me", { method: "GET" }, token);
}

// Retailers
export function fetchRetailers(token: string, search?: string): Promise<Retailer[]> {
  const query = search?.trim() ? `?search=${encodeURIComponent(search.trim())}` : "";
  return request<Retailer[]>(`/api/retailers${query}`, { method: "GET" }, token);
}

export function createRetailer(token: string, payload: RetailerPayload): Promise<Retailer> {
  return request<Retailer>(
    "/api/retailers",
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

export function updateRetailer(
  token: string,
  retailerId: number,
  payload: Partial<RetailerPayload>,
): Promise<Retailer> {
  return request<Retailer>(
    `/api/retailers/${retailerId}`,
    { method: "PATCH", body: JSON.stringify(payload) },
    token,
  );
}

export function deleteRetailer(token: string, retailerId: number): Promise<void> {
  return request<void>(`/api/retailers/${retailerId}`, { method: "DELETE" }, token);
}

// Products
export function fetchProducts(
  token: string,
  options?: { search?: string; lowStock?: boolean },
): Promise<Product[]> {
  const params = new URLSearchParams();
  if (options?.search?.trim()) {
    params.set("search", options.search.trim());
  }
  if (options?.lowStock) {
    params.set("low_stock", "true");
  }
  const qs = params.toString() ? `?${params.toString()}` : "";
  return request<Product[]>(`/api/products${qs}`, { method: "GET" }, token);
}

export function createProduct(token: string, payload: ProductPayload): Promise<Product> {
  return request<Product>(
    "/api/products",
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

export function updateProduct(
  token: string,
  productId: number,
  payload: Partial<ProductPayload>,
): Promise<Product> {
  return request<Product>(
    `/api/products/${productId}`,
    { method: "PATCH", body: JSON.stringify(payload) },
    token,
  );
}

export function deleteProduct(token: string, productId: number): Promise<void> {
  return request<void>(`/api/products/${productId}`, { method: "DELETE" }, token);
}

// Salespersons
export function fetchSalespersons(token: string): Promise<Salesperson[]> {
  return request<Salesperson[]>("/api/salespersons", { method: "GET" }, token);
}

export function updateSalesperson(
  token: string,
  userId: number,
  payload: { name?: string; is_active?: boolean },
): Promise<Salesperson> {
  return request<Salesperson>(
    `/api/salespersons/${userId}`,
    { method: "PATCH", body: JSON.stringify(payload) },
    token,
  );
}

// Sales Activities
export function fetchActivities(token: string, retailerId?: number): Promise<SalesActivity[]> {
  const qs = retailerId ? `?retailer_id=${retailerId}` : "";
  return request<SalesActivity[]>(`/api/activities${qs}`, { method: "GET" }, token);
}

export function createActivity(
  token: string,
  payload: ActivityPayload,
): Promise<SalesActivity> {
  return request<SalesActivity>(
    "/api/activities",
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

// Orders
export function fetchOrders(token: string, statusFilter?: OrderStatus): Promise<Order[]> {
  const qs = statusFilter ? `?status=${statusFilter}` : "";
  return request<Order[]>(`/api/orders${qs}`, { method: "GET" }, token);
}

export function createOrder(token: string, payload: OrderCreatePayload): Promise<Order> {
  return request<Order>(
    "/api/orders",
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

export function updateOrderStatus(
  token: string,
  orderId: number,
  status: OrderStatus,
): Promise<Order> {
  return request<Order>(
    `/api/orders/${orderId}/status`,
    { method: "PATCH", body: JSON.stringify({ status }) },
    token,
  );
}

// Invoices, Payments & Collections
export function fetchInvoices(token: string, statusFilter?: PaymentStatus): Promise<Invoice[]> {
  const qs = statusFilter ? `?status=${statusFilter}` : "";
  return request<Invoice[]>(`/api/invoices${qs}`, { method: "GET" }, token);
}

export function fetchInvoiceDetail(token: string, invoiceId: number): Promise<InvoiceDetail> {
  return request<InvoiceDetail>(`/api/invoices/${invoiceId}`, { method: "GET" }, token);
}

export function createInvoice(
  token: string,
  payload: { order_id: number; net_days?: number },
): Promise<Invoice> {
  return request<Invoice>(
    "/api/invoices",
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

export function recordPayment(token: string, payload: PaymentCreatePayload): Promise<Payment> {
  return request<Payment>(
    "/api/payments",
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

export function fetchOverdueCollections(token: string): Promise<OverdueCollectionsResponse> {
  return request<OverdueCollectionsResponse>("/api/collections/overdue", { method: "GET" }, token);
}

// Executive Analytics & ML
export function fetchAnalyticsSummary(token: string): Promise<AnalyticsSummary> {
  return request<AnalyticsSummary>("/api/analytics/summary", { method: "GET" }, token);
}

export function fetchPaymentRisk(token: string): Promise<PaymentRiskItem[]> {
  return request<PaymentRiskItem[]>("/api/analytics/payment-risk", { method: "GET" }, token);
}

export function fetchDemandForecast(token: string): Promise<DemandForecastItem[]> {
  return request<DemandForecastItem[]>("/api/analytics/demand-forecast", { method: "GET" }, token);
}



