import { useEffect, useState } from 'react';
import StatCard from '../components/StatCard';
import { fetchCustomers, fetchProducts, fetchTransactions } from '../services/api';

function pickFirstNumber(obj, keys) {
  if (!obj || typeof obj !== 'object') return null;
  for (let i = 0; i < keys.length; i += 1) {
    const key = keys[i];
    const val = obj[key];
    if (typeof val === 'number' && !Number.isNaN(val)) return val;
    if (typeof val === 'string' && val.trim() !== '' && !Number.isNaN(Number(val))) {
      return Number(val);
    }
  }
  return null;
}

function getErrorMessage(reason, fallback) {
  if (!reason) return fallback;
  if (typeof reason === 'string') return reason;
  if (reason.message) return reason.message;
  return fallback;
}

export default function DashboardPage({ onNavigate }) {
  const [products, setProducts] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [sectionErrors, setSectionErrors] = useState({
    products: '',
    customers: '',
    transactions: '',
  });

  async function loadDashboardData() {
    setLoading(true);
    setSectionErrors({
      products: '',
      customers: '',
      transactions: '',
    });

    const results = await Promise.allSettled([
      fetchProducts(),
      fetchCustomers(),
      fetchTransactions(),
    ]);

    const nextErrors = {
      products: '',
      customers: '',
      transactions: '',
    };

    const [prodRes, custRes, txRes] = results;

    if (prodRes.status === 'fulfilled') {
      setProducts(Array.isArray(prodRes.value) ? prodRes.value : []);
    } else {
      setProducts([]);
      nextErrors.products = getErrorMessage(prodRes.reason, 'Could not load products.');
    }

    if (custRes.status === 'fulfilled') {
      setCustomers(Array.isArray(custRes.value) ? custRes.value : []);
    } else {
      setCustomers([]);
      nextErrors.customers = getErrorMessage(custRes.reason, 'Could not load customers.');
    }

    if (txRes.status === 'fulfilled') {
      setTransactions(Array.isArray(txRes.value) ? txRes.value : []);
    } else {
      setTransactions([]);
      nextErrors.transactions = getErrorMessage(txRes.reason, 'Could not load transactions.');
    }

    setSectionErrors(nextErrors);
    setLoading(false);
  }

  useEffect(() => {
    loadDashboardData();
  }, []);

  const saleTransactions = transactions.filter((t) =>
    String((t && (t.transaction_type || t.type)) || '')
      .toUpperCase()
      .includes('SALE')
  );

  const totalSalesAmount = saleTransactions.reduce((acc, t) => {
    const amt = pickFirstNumber(t, ['amount', 'total_amount']);
    return amt !== null ? acc + amt : acc;
  }, 0);

  const totalStockUnits = products.reduce((acc, p) => {
    const qty = pickFirstNumber(p, ['stock_quantity', 'stock', 'quantity', 'available_stock']);
    return qty !== null ? acc + qty : acc;
  }, 0);

  const recentTransactions = transactions.slice(0, 5);

  const hasTxError = Boolean(sectionErrors.transactions);
  const hasProdError = Boolean(sectionErrors.products);
  const hasCustError = Boolean(sectionErrors.customers);
  const hasAnyError = hasTxError || hasProdError || hasCustError;

  const totalSalesDisplay = hasTxError
    ? 'Unavailable'
    : saleTransactions.length > 0
      ? '₹' + totalSalesAmount.toLocaleString('en-IN')
      : '—';

  const transactionsCountDisplay = hasTxError ? 'Unavailable' : transactions.length;

  const stockDisplay = hasProdError
    ? 'Unavailable'
    : products.length > 0
      ? totalStockUnits + ' units'
      : '—';

  const customersCountDisplay = hasCustError ? 'Unavailable' : customers.length;

  function handleViewAll() {
    if (typeof onNavigate === 'function') {
      onNavigate('transactions');
    }
  }

  return (
    <section className="page">
      <div className="page-header">
        <div>
          <h2>Dashboard</h2>
          <p>Quick view of sales, stock, customers, and recent activity.</p>
        </div>
        <button
          type="button"
          className="secondary-btn"
          onClick={loadDashboardData}
          disabled={loading}
        >
          {loading ? 'Refreshing...' : 'Refresh'}
        </button>
      </div>

      {loading ? (
        <div className="info-box" role="status">
          Loading dashboard data...
        </div>
      ) : null}

      {!loading && hasAnyError ? (
        <div className="error-box" role="alert">
          <strong>Some dashboard data could not be loaded:</strong>
          <ul className="small-note">
            {hasProdError ? <li>Products: {sectionErrors.products}</li> : null}
            {hasCustError ? <li>Customers: {sectionErrors.customers}</li> : null}
            {hasTxError ? <li>Transactions: {sectionErrors.transactions}</li> : null}
          </ul>
          <p className="small-note">
            Working sections remain visible. Verify FastAPI is running on http://127.0.0.1:8000 if
            needed.
          </p>
        </div>
      ) : null}

      {!loading ? (
        <div className="page">
          <div className="stats-grid">
            <StatCard
              title="Total Sales"
              value={totalSalesDisplay}
              subtitle={
                hasTxError ? 'Transactions endpoint failed' : 'From recorded sale transactions'
              }
            />
            <StatCard
              title="Total Transactions"
              value={transactionsCountDisplay}
              subtitle="Sales, payments & restocks"
            />
            <StatCard
              title="Available Stock"
              value={stockDisplay}
              subtitle={
                hasProdError ? 'Products endpoint failed' : products.length + ' products listed'
              }
            />
            <StatCard
              title="Customers"
              value={customersCountDisplay}
              subtitle={
                hasCustError ? 'Customers endpoint failed' : 'Registered shop customers'
              }
            />
          </div>

          <div className="card">
            <div className="card-header">
              <h3>Recent Transactions</h3>
              <button type="button" className="link-btn" onClick={handleViewAll}>
                View all
              </button>
            </div>

            {hasTxError ? (
              <p className="empty-text">
                Unable to load recent transactions right now ({sectionErrors.transactions}).
              </p>
            ) : recentTransactions.length === 0 ? (
              <p className="empty-text">No transactions found yet.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Type</th>
                      <th>Description</th>
                      <th>Amount</th>
                      <th>Date</th>
                    </tr>
                  </thead>
                  <tbody>
                    {recentTransactions.map((tx, idx) => {
                      const amt = pickFirstNumber(tx, ['amount', 'total_amount']);
                      const txType = (tx && (tx.transaction_type || tx.type)) || 'RECORD';
                      const txDesc = (tx && (tx.description || tx.note)) || '—';
                      const txDate =
                        tx && tx.created_at
                          ? new Date(tx.created_at).toLocaleString('en-IN')
                          : '—';

                      return (
                        <tr key={tx && tx.id != null ? tx.id : idx}>
                          <td>
                            <span className="badge">{txType}</span>
                          </td>
                          <td>{txDesc}</td>
                          <td>{amt !== null ? '₹' + amt.toLocaleString('en-IN') : '—'}</td>
                          <td>{txDate}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      ) : null}
    </section>
  );
}