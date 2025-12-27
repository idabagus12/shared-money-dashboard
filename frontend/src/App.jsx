import { useEffect, useState } from "react";

const API_URL = "http://127.0.0.1:8000";

function App() {
  const [transactions, setTransactions] = useState([]);

  const [form, setForm] = useState({
    amount: "",
    type: "expense",
    category: "",
    account: "",
    description: "",
  });

  const fetchTransactions = () => {
    fetch(`${API_URL}/transactions`)
      .then((res) => res.json())
      .then((data) => setTransactions(data));
  };

  useEffect(() => {
    fetchTransactions();
  }, []);

  const submitTransaction = (e) => {
    e.preventDefault();

    fetch(`${API_URL}/transactions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        amount: Number(form.amount),
        type: form.type,
        category: form.category,
        account: form.account,
        description: form.description,
      }),
    }).then(() => {
      setForm({
        amount: "",
        type: "expense",
        category: "",
        account: "",
        description: "",
      });
      fetchTransactions();
    });
  };

  return (
    <div style={{ padding: "20px" }}>
      <h2>Shared Money Dashboard</h2>

      <h3>Tambah Transaksi</h3>
      <form onSubmit={submitTransaction}>
        <input
          placeholder="Jumlah"
          value={form.amount}
          onChange={(e) => setForm({ ...form, amount: e.target.value })}
        />
        <select
          value={form.type}
          onChange={(e) => setForm({ ...form, type: e.target.value })}
        >
          <option value="expense">Expense</option>
          <option value="income">Income</option>
        </select>
        <input
          placeholder="Kategori"
          value={form.category}
          onChange={(e) => setForm({ ...form, category: e.target.value })}
        />
        <input
          placeholder="Akun"
          value={form.account}
          onChange={(e) => setForm({ ...form, account: e.target.value })}
        />
        <input
          placeholder="Deskripsi (opsional)"
          value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
        />
        <button type="submit">Simpan</button>
      </form>

      <hr />

      <h3>Daftar Transaksi</h3>
      <table border="1" cellPadding="8">
        <thead>
          <tr>
            <th>Tanggal</th>
            <th>Tipe</th>
            <th>Jumlah</th>
            <th>Kategori</th>
            <th>Akun</th>
            <th>Deskripsi</th>
          </tr>
        </thead>
        <tbody>
          {transactions.map((t) => (
            <tr key={t.id}>
              <td>{new Date(t.timestamp_input).toLocaleDateString()}</td>
              <td>{t.type}</td>
              <td>{t.amount}</td>
              <td>{t.category}</td>
              <td>{t.account}</td>
              <td>{t.description}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default App;
