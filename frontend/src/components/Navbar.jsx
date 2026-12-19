export default function Navbar({ activeTab, setActiveTab }) {
  const tabs = [
    { id: 'dashboard', label: 'Dashboard' },
    { id: 'inventory', label: 'Inventory' },
    { id: 'customers', label: 'Customers' },
    { id: 'transactions', label: 'Transactions' },
    { id: 'copilot', label: 'Voice / Receipt Copilot' },
  ];

  return (
    <header className="navbar">
      <div className="navbar-brand">
        <h1>Vyapar Copilot</h1>
        <p>Shopkeeper Dashboard</p>
      </div>

      <nav className="navbar-tabs" aria-label="Main sections">
        {tabs.map((tab) => {
          const btnClass =
            activeTab === tab.id ? 'nav-btn active' : 'nav-btn';
          return (
            <button
              key={tab.id}
              type="button"
              className={btnClass}
              onClick={() => setActiveTab(tab.id)}
            >
              {tab.label}
            </button>
          );
        })}
      </nav>
    </header>
  );
}