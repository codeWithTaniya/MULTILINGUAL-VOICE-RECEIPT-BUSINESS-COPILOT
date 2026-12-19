async function handleResponse(response) {
  if (!response.ok) {
    let errorMessage = 'Request failed with status ' + response.status;
    try {
      const errorData = await response.json();
      if (errorData.detail) {
        errorMessage =
          typeof errorData.detail === 'string'
            ? errorData.detail
            : JSON.stringify(errorData.detail);
      }
    } catch {
      // Ignore JSON parse failure and keep default status message
    }
    throw new Error(errorMessage);
  }
  return response.json();
}

export async function fetchProducts() {
  const response = await fetch('/products/');
  return handleResponse(response);
}

export async function fetchCustomers() {
  const response = await fetch('/customers/');
  return handleResponse(response);
}

export async function fetchTransactions() {
  const response = await fetch('/transactions/');
  return handleResponse(response);
}

export async function runCopilotCommand({ rawInput, inputType = 'text', extractedData = null }) {
  const response = await fetch('/copilot/run', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      raw_input: rawInput,
      input_type: inputType,
      extracted_data: extractedData,
    }),
  });
  return handleResponse(response);
}

export async function approveCopilotThread(threadId) {
  const response = await fetch('/copilot/approve', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      thread_id: threadId,
    }),
  });
  return handleResponse(response);
}
export async function uploadReceipt(file) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch('/receipts/upload', {
    method: 'POST',
    body: formData,
  });

  return handleResponse(response);
}
