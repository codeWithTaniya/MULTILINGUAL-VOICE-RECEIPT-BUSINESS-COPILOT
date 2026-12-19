import { useEffect, useState } from 'react';
import { fetchCustomers } from '../services/api';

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

export default function CustomersPage() {
  const [customers, setCustomers] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function loadCustomers() {
    setLoading(true);
    setError('');
    try {
      const data = await fetchCustomers();
      setCustomers(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err && err.message ? err.message : 'Failed to load customers');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadCustomers();
  }, []);

  const query = search.trim().toLowerCase();
  const filteredCustomers = customers.filter((customer) => {
    if (!query) return true;
    const name = String(
      (customer && (customer.name || customer.customer_name || customer.full_name)) || ''
    ).toLowerCase();
    const phone = String(
      (customer && (customer.phone || customer.phone_number || customer.mobile)) || ''
    ).toLowerCase();
    return name.includes(query) || phone.includes(query);
  });

  return (
    <section className="page">
      <div className="page-header">
        <div>
          <h2>Customers</h2>
          <p>Customer list and pending udhaar balances from backend.</p>
        </div>
        <button type="button" className="secondary-btn" onClick={loadCustomers}>
          Refresh
        </button>
      </div>

      {loading ? <div className="info-box">Loading customers...</div> : null}

      {error ? (
        <div className="error-box">
          <strong>Backend error:</strong> {error}
        </div>
      ) : null}

      {!loading && !error ? (
        <div className="card">
          <div className="card-header">
            <h3>Customers ({filteredCustomers.length})</h3>
            <input
              type="text"
              placeholder="Search name or phone..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{
                maxWidth: '240px',
                padding: '8px 12px',
                borderRadius: '8px',
                border: '1px solid #d1d5db',
              }}
            />
          </div>

          {filteredCustomers.length === 0 ? (
            <p className="empty-text">No customers found.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Customer</th>
                    <th>Phone</th>
                    <th>Pending Dues</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredCustomers.map((customer, idx) => {
                    const name =
                      (customer &&
                        (customer.name || customer.customer_name || customer.full_name)) ||
                      'Customer';
                    const phone =
                      (customer &&
                        (customer.phone || customer.phone_number || customer.mobile)) ||
                      '—';
                    const due = pickNumber(customer, [
                      'udhaar_balance',
                      'pending_dues',
                      'outstanding_balance',
                      'due_amount',
                      'balance',
                    ]);

                    return (
                      <tr key={customer && customer.id != null ? customer.id : idx}>
                        <td>
                          <strong>{name}</strong>
                        </td>
                        <td>{phone}</td>
                        <td>
                          <span className="badge">
                            {due !== null ? '₹' + due.toLocaleString('en-IN') : '—'}
                          </span>
                        </td>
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