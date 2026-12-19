import { useEffect, useState } from 'react';
import { fetchProducts } from '../services/api';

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

export default function InventoryPage() {
  const [products, setProducts] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function loadProducts() {
    setLoading(true);
    setError('');
    try {
      const data = await fetchProducts();
      setProducts(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err && err.message ? err.message : 'Failed to load products');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadProducts();
  }, []);

  const query = search.trim().toLowerCase();
  const filteredProducts = products.filter((item) => {
    if (!query) return true;
    const name = String((item && (item.name || item.product_name || item.title)) || '').toLowerCase();
    const unit = String((item && (item.unit || item.category)) || '').toLowerCase();
    return name.includes(query) || unit.includes(query);
  });

  return (
    <section className="page">
      <div className="page-header">
        <div>
          <h2>Inventory</h2>
          <p>Products and stock quantities from backend.</p>
        </div>
        <button type="button" className="secondary-btn" onClick={loadProducts}>
          Refresh
        </button>
      </div>

      {loading ? <div className="info-box">Loading inventory...</div> : null}

      {error ? (
        <div className="error-box">
          <strong>Backend error:</strong> {error}
        </div>
      ) : null}

      {!loading && !error ? (
        <div className="card">
          <div className="card-header">
            <h3>Products ({filteredProducts.length})</h3>
            <input
              type="text"
              placeholder="Search product..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{ maxWidth: '240px', padding: '8px 12px', borderRadius: '8px', border: '1px solid #d1d5db' }}
            />
          </div>

          {filteredProducts.length === 0 ? (
            <p className="empty-text">No products found.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Product</th>
                    <th>Unit / Category</th>
                    <th>Price</th>
                    <th>Stock</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredProducts.map((item, idx) => {
                    const name = (item && (item.name || item.product_name || item.title)) || 'Item';
                    const unit = (item && (item.unit || item.category)) || '—';
                    const price = pickNumber(item, ['price', 'unit_price', 'selling_price', 'rate']);
                    const stock = pickNumber(item, [
                      'stock_quantity',
                      'stock',
                      'quantity',
                      'available_stock',
                    ]);

                    return (
                      <tr key={item && item.id != null ? item.id : idx}>
                        <td>
                          <strong>{name}</strong>
                        </td>
                        <td>{unit}</td>
                        <td>{price !== null ? '₹' + price.toLocaleString('en-IN') : '—'}</td>
                        <td>
                          <span className="badge">
                            {stock !== null ? stock + ' units' : '—'}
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