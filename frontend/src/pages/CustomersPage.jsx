import { useEffect, useState } from 'react';
import { fetchCustomers } from '../services/api';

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
      setError(
        err && err.message
          ? err.message
          : 'Could not load customers from the server. Please try again.'
      );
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
          <p>Registered shop customers from the backend.</p>
        </div>
        <button
          type="button"
          className="secondary-btn"
          onClick={loadCustomers}
          disabled={loading}
        >
          {loading ? 'Refreshing...' : 'Refresh'}
        </button>
      </div>

      {loading ? (
        <div className="info-box" role="status">
          Loading customers...
        </div>
      ) : null}

      {!loading && error ? (
        <div className="error-box" role="alert">
          <strong>Unable to load customers:</strong> {error}
          <p className="small-note">
            Verify FastAPI is running on http://127.0.0.1:8000 and click Refresh to try again.
          </p>
        </div>
      ) : null}

      {!loading && !error ? (
        <div className="card">
          <div className="card-header" style={{ flexWrap: 'wrap', gap: '12px' }}>
            <h3>Customers ({filteredCustomers.length})</h3>
            <input
              type="text"
              placeholder="Search name or phone..."
              aria-label="Search customers"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{
                width: '100%',
                maxWidth: '260px',
                padding: '8px 12px',
                borderRadius: '8px',
                border: '1px solid #d1d5db',
              }}
            />
          </div>

          {customers.length === 0 ? (
            <p className="empty-text">No customers found yet.</p>
          ) : filteredCustomers.length === 0 ? (
            <div className="empty-text">
              <p>No customers match &ldquo;{search.trim()}&rdquo;.</p>
              <button
                type="button"
                className="link-btn"
                onClick={() => setSearch('')}
              >
                Clear search
              </button>
            </div>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Customer</th>
                    <th>Phone</th>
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

                    return (
                      <tr key={customer && customer.id != null ? customer.id : idx}>
                        <td>
                          <strong>{name}</strong>
                        </td>
                        <td>{phone}</td>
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