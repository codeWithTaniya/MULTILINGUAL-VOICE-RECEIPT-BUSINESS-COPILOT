import { useEffect, useState } from 'react';
import { fetchTransactions } from '../services/api';

function pickNumber(obj, keys) {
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

export default function TransactionsPage() {
  const [transactions, setTransactions] = useState([]);
  const [typeFilter, setTypeFilter] = useState('ALL');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function loadTransactions() {
    setLoading(true);
    setError('');
    try {
      const data = await fetchTransactions();
      setTransactions(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err && err.message ? err.message : 'Failed to load transactions');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadTransactions();
  }, []);

  const filtered = transactions.filter((tx) => {
    if (typeFilter === 'ALL') return true;
    const rawType = String((tx && (tx.transaction_type || tx.type)) || '').toUpperCase();
    return rawType.includes(typeFilter);
  });

  return (
    <section className="page">
      <div className="page-header">
        <div>
          <h2>Transactions</h2>
          <p>Sales, customer payments, and restock records from backend.</p>
        </div>
        <button type="button" className="secondary-btn" onClick={loadTransactions}>
          Refresh
        </button>
      </div>

      {loading ? <div className="info-box">Loading transactions...</div> : null}

      {error ? (
        <div className="error-box">
          <strong>Backend error:</strong> {error}
        </div>
      ) : null}

      {!loading && !error ? (
        <div className="card">
          <div className="card-header">
            <h3>History ({filtered.length})</h3>
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              aria-label="Filter transactions by type"
              style={{
                maxWidth: '200px',
                padding: '8px 12px',
                borderRadius: '8px',
                border: '1px solid #d1d5db',
                background: '#ffffff',
              }}
            >
              <option value="ALL">All Types</option>
              <option value="SALE">Sales</option>
              <option value="PAYMENT">Payments</option>
              <option value="RESTOCK">Restocks</option>
            </select>
          </div>

          {filtered.length === 0 ? (
            <p className="empty-text">No transactions found.</p>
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
                  {filtered.map((tx, idx) => {
                    const txType = (tx && (tx.transaction_type || tx.type)) || 'RECORD';
                    const desc = (tx && (tx.description || tx.note)) || '—';
                    const amount = pickNumber(tx, ['amount', 'total_amount']);
                    const dateText =
                      tx && tx.created_at
                        ? new Date(tx.created_at).toLocaleString('en-IN')
                        : '—';

                    return (
                      <tr key={tx && tx.id != null ? tx.id : idx}>
                        <td>
                          <span className="badge">{txType}</span>
                        </td>
                        <td>{desc}</td>
                        <td>{amount !== null ? '₹' + amount.toLocaleString('en-IN') : '—'}</td>
                        <td>{dateText}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      ) : null}
    </section>
  );
}