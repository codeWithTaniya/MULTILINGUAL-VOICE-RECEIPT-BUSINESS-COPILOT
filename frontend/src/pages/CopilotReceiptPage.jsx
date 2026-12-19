import { useState } from 'react';
import {
  approveCopilotThread,
  runCopilotCommand,
  uploadReceipt,
} from '../services/api';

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
  const [receiptFile, setReceiptFile] = useState(null);
  const [extractedJsonText, setExtractedJsonText] = useState('');
  const [receiptPreview, setReceiptPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [threadId, setThreadId] = useState('');
  const [loading, setLoading] = useState(false);
  const [approving, setApproving] = useState(false);
  const [error, setError] = useState('');
  const [statusMessage, setStatusMessage] = useState('');

  function handleFileChange(e) {
    const file = e.target.files && e.target.files[0];
    setReceiptFile(file || null);
    setReceiptPreview(null);
    setResult(null);
    setThreadId('');
    setError('');
    setStatusMessage('');
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setStatusMessage('');
    setResult(null);
    setReceiptPreview(null);
    setThreadId('');

    let parsedExtracted = null;

    if (extractedJsonText.trim()) {
      try {
        parsedExtracted = JSON.parse(extractedJsonText);
      } catch {
        setError('Extracted JSON is not valid. Please check syntax or leave it empty.');
        return;
      }
    }

    if (inputType === 'receipt' && receiptFile) {
      setLoading(true);
      try {
        const preview = await uploadReceipt(receiptFile);
        setReceiptPreview(preview);
        setStatusMessage(
          preview.ready_for_copilot
            ? 'Receipt processed. Review the extracted information before confirming.'
            : 'Receipt processed, but clarification is required before continuing.'
        );
      } catch (err) {
        setError(err && err.message ? err.message : 'Failed to process receipt');
      } finally {
        setLoading(false);
      }
      return;
    }

    if (!rawInput.trim() && !parsedExtracted) {
      setError('Please enter a voice/text command or select a receipt image.');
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

  async function handleConfirmReceipt() {
    const payload = receiptPreview && receiptPreview.copilot_payload;

    if (!payload) {
      setError('No valid Copilot payload is available.');
      return;
    }

    setLoading(true);
    setError('');
    setStatusMessage('');

    try {
      const response = await runCopilotCommand({
        rawInput: payload.raw_input,
        inputType: payload.input_type,
        extractedData: payload.extracted_data,
      });

      setResult(response);
      const nextThreadId = extractThreadId(response);
      setThreadId(nextThreadId);
      setStatusMessage(
        nextThreadId
          ? 'Receipt details submitted. Approval is pending.'
          : 'Copilot request completed.'
      );
    } catch (err) {
      setError(err && err.message ? err.message : 'Failed to submit receipt details');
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
      setStatusMessage('Approval response received from backend.');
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
          <p>Send shopkeeper commands or upload receipts for OCR and extraction.</p>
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

        {inputType !== 'receipt' ? (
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
        ) : (
          <>
            <div className="form-group">
              <label htmlFor="receiptFile">Receipt Image</label>
              <input
                id="receiptFile"
                type="file"
                accept=".jpg,.jpeg,.png,.bmp,.webp,.tif,.tiff"
                onChange={handleFileChange}
              />
              {receiptFile ? (
                <span className="small-note">Selected: {receiptFile.name}</span>
              ) : null}
              <span className="small-note">Maximum file size: 10 MB.</span>
            </div>

            <div className="form-group">
              <label htmlFor="extractedJson">Manual Extracted JSON (optional)</label>
              <textarea
                id="extractedJson"
                rows={3}
                placeholder='{"intent": "RESTOCK", "product_id": 1, "quantity": 5, "unit_cost": "7"}'
                value={extractedJsonText}
                onChange={(e) => setExtractedJsonText(e.target.value)}
              />
            </div>
          </>
        )}

        <div>
          <button type="submit" className="primary-btn" disabled={loading}>
            {loading
              ? 'Processing...'
              : inputType === 'receipt' && receiptFile
                ? 'Upload & Process Receipt'
                : 'Run Copilot'}
          </button>
        </div>
      </form>

      {error ? (
        <div className="error-box">
          <strong>Error:</strong> {error}
        </div>
      ) : null}

      {statusMessage ? <div className="status-box">{statusMessage}</div> : null}

      {receiptPreview ? (
        <div className="response-box">
          <strong>Receipt OCR Preview</strong>
          <p>
            Ready for Copilot: {receiptPreview.ready_for_copilot ? 'Yes' : 'No'}
          </p>

          {receiptPreview.clarification_questions?.length > 0 ? (
            <>
              <strong>Clarification required</strong>
              <ul>
                {receiptPreview.clarification_questions.map((question, index) => (
                  <li key={index}>{question}</li>
                ))}
              </ul>
            </>
          ) : null}

          <pre>{JSON.stringify(receiptPreview, null, 2)}</pre>

          {receiptPreview.ready_for_copilot && receiptPreview.copilot_payload ? (
            <button
              type="button"
              className="primary-btn"
              onClick={handleConfirmReceipt}
              disabled={loading}
            >
              {loading ? 'Submitting...' : 'Confirm Details & Send to Copilot'}
            </button>
          ) : null}
        </div>
      ) : null}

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
