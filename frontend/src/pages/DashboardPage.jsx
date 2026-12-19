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

export default function DashboardPage({ onNavigate }) {
  const [products, setProducts] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function loadDashboardData() {
    setLoading(true);
    setError('');
    try {
      const results = await Promise.all([
        fetchProducts(),
        fetchCustomers(),
        fetchTransactions(),
      ]);
      const prodData = results[0];
      const custData = results[1];
      const txData = results[2];

      setProducts(Array.isArray(prodData) ? prodData : []);
      setCustomers(Array.isArray(custData) ? custData : []);
      setTransactions(Array.isArray(txData) ? txData : []);
    } catch (err) {
      setError(err && err.message ? err.message : 'Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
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

  const totalPendingDues = customers.reduce((acc, c) => {
    const due = pickFirstNumber(c, [
      'udhaar_balance',
      'pending_dues',
      'outstanding_balance',
      'due_amount',
      'balance',
    ]);
    return due !== null ? acc + due : acc;
  }, 0);

  const recentTransactions = transactions.slice(0, 5);

  const totalSalesDisplay =
    saleTransactions.length > 0 ? '₹' + totalSalesAmount.toLocaleString('en-IN') : '—';
  const stockDisplay = products.length > 0 ? totalStockUnits + ' units' : '—';
  const duesDisplay =
    customers.length > 0 ? '₹' + totalPendingDues.toLocaleString('en-IN') : '—';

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
          <p>Quick view of sales, stock, dues, and recent activity.</p>
        </div>
        <button type="button" className="secondary-btn" onClick={loadDashboardData}>
          Refresh
        </button>
      </div>

      {loading ? <div className="info-box">Loading dashboard data...</div> : null}

      {error ? (
        <div className="error-box">
          <strong>Backend error:</strong> {error}
          <p className="small-note">
            Make sure FastAPI backend is running on http://127.0.0.1:8000.
          </p>
        </div>
      ) : null}

      {!loading && !error ? (
        <div className="page">
          <div className="stats-grid">
            <StatCard
              title="Total Sales"
              value={totalSalesDisplay}
              subtitle="From recorded sale transactions"
            />
            <StatCard
              title="Total Transactions"
              value={transactions.length}
              subtitle="Sales, payments & restocks"
            />
            <StatCard
              title="Available Stock"
              value={stockDisplay}
              subtitle={products.length + ' products listed'}
            />
            <StatCard
              title="Pending Customer Dues"
              value={duesDisplay}
              subtitle={customers.length + ' customers'}
            />
          </div>

          <div className="card">
            <div className="card-header">
              <h3>Recent Transactions</h3>
              <button type="button" className="link-btn" onClick={handleViewAll}>
                View all
              </button>
            </div>

            {recentTransactions.length === 0 ? (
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