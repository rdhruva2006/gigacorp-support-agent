const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/**
 * Send a chat message to the backend.
 * @param {string} threadId - The current conversation thread ID.
 * @param {string} message  - The user's message text.
 * @returns {Promise<{answer: string, sources: Array, thread_id: string} | {error: string}>}
 */
export async function sendMessage(threadId, message) {
  try {
    const response = await fetch(`${API_URL}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ thread_id: threadId, message }),
    });

    if (!response.ok) {
      const errorBody = await response.text();
      return { error: `Server error (${response.status}): ${errorBody}` };
    }

    const data = await response.json();
    return data;
  } catch (err) {
    return { error: `Network error: ${err.message}. Is the backend running?` };
  }
}

/**
 * Create a new conversation session.
 * @returns {Promise<{thread_id: string} | {error: string}>}
 */
export async function createSession() {
  try {
    const response = await fetch(`${API_URL}/new-session`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
    });

    if (!response.ok) {
      const errorBody = await response.text();
      return { error: `Failed to create session (${response.status}): ${errorBody}` };
    }

    const data = await response.json();
    return data;
  } catch (err) {
    return { error: `Network error: ${err.message}. Is the backend running?` };
  }
}

/**
 * Check if the backend API is healthy.
 * @returns {Promise<{status: string} | {error: string}>}
 */
export async function healthCheck() {
  try {
    const response = await fetch(`${API_URL}/health`, {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' },
    });

    if (!response.ok) {
      return { error: `Health check failed (${response.status})` };
    }

    const data = await response.json();
    return data;
  } catch (err) {
    return { error: `Backend unreachable: ${err.message}` };
  }
}
