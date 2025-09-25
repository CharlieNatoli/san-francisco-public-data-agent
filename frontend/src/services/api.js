const API_BASE_URL = window._env_?.API_BASE_URL || 'http://localhost:8080';

export const streamChat = async (question, threadId, onMessage, onError) => {
  try {
    const response = await fetch(`${API_BASE_URL}/agent_chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        question,
        thread_id: threadId,
        stream: true
      })
    });

    if (!response.ok) {
      if (response.status === 429) {
        // Rate limit exceeded - parse the response for details
        try {
          const rateLimitInfo = await response.json();
          const rateLimitError = new Error('Rate limit exceeded');
          rateLimitError.isRateLimit = true;
          rateLimitError.rateLimitData = rateLimitInfo.detail;
          throw rateLimitError;
        } catch (parseError) {
          // Fallback if parsing fails
          const rateLimitError = new Error('Rate limit exceeded');
          rateLimitError.isRateLimit = true;
          rateLimitError.rateLimitData = { daily_limit: 2, reset_time: 'midnight UTC' };
          throw rateLimitError;
        }
      }
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      
      if (done) {
        break;
      }

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6));
            onMessage(data);
          } catch (e) {
            console.error('Error parsing SSE data:', e);
          }
        }
      }
    }
  } catch (error) {
    console.error('Stream error:', error);
    onError(error);
  }
};