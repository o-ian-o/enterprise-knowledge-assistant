import { useState, useEffect } from 'react';
import { BarChart2, Play } from 'lucide-react';
import { evaluation } from '../api/client';
import './Evaluation.css';

export default function EvaluationPage() {
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchRuns();
  }, []);

  const fetchRuns = async () => {
    try {
      const res = await evaluation.getRuns();
      setRuns(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-8" style={{ padding: '2rem' }}>
      <div className="flex justify-between items-center mb-6" style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '1.5rem' }}>
        <h1>RAG Evaluation Metrics</h1>
        <button className="btn btn-primary">
          <Play size={18} /> Run New Evaluation
        </button>
      </div>

      <div className="eval-stats-grid mb-8">
        <div className="card glass p-6">
          <h3 className="text-muted">Faithfulness</h3>
          <div className="text-3xl font-bold text-success">92%</div>
          <p className="text-sm text-muted mt-2">Answers grounded in context</p>
        </div>
        <div className="card glass p-6">
          <h3 className="text-muted">Hallucination Rate</h3>
          <div className="text-3xl font-bold text-primary">4%</div>
          <p className="text-sm text-muted mt-2">Information not in context</p>
        </div>
        <div className="card glass p-6">
          <h3 className="text-muted">Context Precision</h3>
          <div className="text-3xl font-bold text-accent">88%</div>
          <p className="text-sm text-muted mt-2">Relevant chunks retrieved</p>
        </div>
      </div>

      <h2>Recent Evaluation Runs</h2>
      <div className="card glass">
        <table className="eval-table w-full">
          <thead>
            <tr>
              <th>Run Name</th>
              <th>Method</th>
              <th>Questions</th>
              <th>Faithfulness</th>
              <th>Hallucination</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {runs.length === 0 ? (
              <tr><td colSpan="6" className="text-center p-4">No evaluation runs yet.</td></tr>
            ) : (
              runs.map(run => (
                <tr key={run.id}>
                  <td>{run.name}</td>
                  <td><span className="badge">{run.method}</span></td>
                  <td>{run.num_questions}</td>
                  <td>{run.avg_faithfulness ? `${(run.avg_faithfulness * 100).toFixed(1)}%` : '-'}</td>
                  <td>{run.avg_hallucination_score ? `${(run.avg_hallucination_score * 100).toFixed(1)}%` : '-'}</td>
                  <td><span className={`status-${run.status}`}>{run.status}</span></td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
