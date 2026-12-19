import { useState } from 'react';
import { approveCopilotThread, runCopilotCommand } from '../services/api';

function extractThreadId(data) {
  if (!data || typeof data !== 'object') return '';
  return (
    data.thread_id ||
    data.threadId ||
    (data.interrupt && data.interrupt.thread_id) ||
    ''
  );
}

export default function CopilotReceiptPage() {
  const [inputType, setInputType] = useState('text');
  const [rawInput, setRawInput] = useState('');
  const [receiptFileName, setReceiptFileName] = useState('');
  const [extractedJsonText, setExtractedJsonText] = useState('');
  const [result, setResult] = useState(null);
  const [threadId, setThreadId] = useState('');
  const [loading, setLoading] = useState(false);
  const [approving, setApproving] = useState(false);
  const [error, setError] = useState('');
  const [statusMessage, setStatusMessage] = useState('');

  function handleFileChange(e) {
    const file = e.target.files && e.target.files[0];
    if (!file) {
      setReceiptFileName('');
      return;
    }
    setReceiptFileName(file.name);
    if (!rawInput.trim()) {
      setRawInput('Receipt uploaded: ' + file.name);
    }
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setStatusMessage('');

    let parsedExtracted = null;
    if (extractedJsonText.trim()) {
      try {
        parsedExtracted = JSON.parse(extractedJsonText);
      } catch {
        setError('Extracted JSON is not valid. Please check syntax or leave it empty.');
        return;
      }
    }

    if (!rawInput.trim() && !parsedExtracted) {
      setError('Please enter a voice/text command or receipt details.');
      return;
    }

    setLoading(true);
    try {
      const response = await runCopilotCommand({
        rawInput: rawInput.trim(),
        inputType,
        extractedData: parsedExtracted,
      });
      setResult(response);
      const nextThreadId = extractThreadId(response);
      setThreadId(nextThreadId);
      setStatusMessage(
        nextThreadId
          ? 'Backend asked for approval. Review response and click Approve.'
          : 'Copilot request completed.'
      );
    } catch (err) {
      setError(err && err.message ? err.message : 'Failed to run copilot command');
    } finally {
      setLoading(false);
    }
  }

  async function handleApprove() {
    if (!threadId.trim()) return;
    setApproving(true);
    setError('');
    setStatusMessage('');
    try {
      const response = await approveCopilotThread(threadId.trim());
      setResult(response);
      setThreadId(extractThreadId(response));
      setStatusMessage('Approved and sent to backend.');
    } catch (err) {
      setError(err && err.message ? err.message : 'Failed to approve thread');
    } finally {
      setApproving(false);
    }
  }

  return (
    <section className="page">
      <div className="page-header">
        <div>
          <h2>Voice / Receipt Copilot</h2>
          <p>Send shopkeeper commands or receipt details to the FastAPI copilot backend.</p>
        </div>
      </div>

      <form className="card form-grid" onSubmit={handleSubmit}>
        <div className="form-group">
          <label htmlFor="inputType">Input Type</label>
          <select
            id="inputType"
            value={inputType}
            onChange={(e) => setInputType(e.target.value)}
          >
            <option value="text">Text Command (Hindi / Hinglish / English)</option>
            <option value="voice">Voice Transcript</option>
            <option value="receipt">Receipt Upload</option>
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="rawInput">Command / Transcript / Note</label>
          <textarea
            id="rawInput"
            rows={3}
            placeholder="Example: Ramesh ko 2 packet chawal udhaar diya 120 rupees"
            value={rawInput}
            onChange={(e) => setRawInput(e.target.value)}
          />
        </div>

        {inputType === 'receipt' ? (
          <>
            <div className="form-group">
              <label htmlFor="receiptFile">Receipt Image (optional reference)</label>
              <input
                id="receiptFile"
                type="file"
                accept="image/*"
                onChange={handleFileChange}
              />
              {receiptFileName ? (
                <span className="small-note">Selected: {receiptFileName}</span>
              ) : null}
            </div>

            <div className="form-group">
              <label htmlFor="extractedJson">Extracted Receipt JSON (optional)</label>
              <textarea
                id="extractedJson"
                rows={3}
                placeholder='{"vendor": "Distributor", "total": 500}'
                value={extractedJsonText}
                onChange={(e) => setExtractedJsonText(e.target.value)}
              />
            </div>
          </>
        ) : null}

        <div>
          <button type="submit" className="primary-btn" disabled={loading}>
            {loading ? 'Sending...' : 'Run Copilot'}
          </button>
        </div>
      </form>

      {error ? (
        <div className="error-box">
          <strong>Error:</strong> {error}
        </div>
      ) : null}

      {statusMessage ? <div className="status-box">{statusMessage}</div> : null}

      {threadId ? (
        <div className="card">
          <div className="card-header">
            <h3>Approval Pending</h3>
            <span className="badge">Thread: {threadId}</span>
          </div>
          <button
            type="button"
            className="primary-btn"
            onClick={handleApprove}
            disabled={approving}
          >
            {approving ? 'Approving...' : 'Approve & Continue'}
          </button>
        </div>
      ) : null}

      {result ? (
        <div className="response-box">
          <strong>Backend Response</strong>
          <pre>{JSON.stringify(result, null, 2)}</pre>
        </div>
      ) : null}
    </section>
  );
}