import { useState } from 'react';

function ChatPanel({ messages, setMessages }) {
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();

    const trimmedQuestion = question.trim();
    if (!trimmedQuestion) {
      return;
    }

    setLoading(true);

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ question: trimmedQuestion }),
      });

      const payload = await response.json();

      setMessages((currentMessages) => [
        ...currentMessages,
        {
          question: trimmedQuestion,
          answer: payload?.data?.answer || 'No answer returned.',
          intent: payload?.data?.intent || 'unknown',
        },
      ]);

      setQuestion('');
    } catch (error) {
      setMessages((currentMessages) => [
        ...currentMessages,
        {
          question: trimmedQuestion,
          answer: 'Request failed.',
          intent: 'error',
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="chat-layout">
      <div className="chat-messages">
        {messages.length === 0 ? <p>No messages yet.</p> : null}

        {messages.map((message, index) => (
          <div key={`${message.question}-${index}`} className="chat-message">
            <p><strong>Q:</strong> {message.question}</p>
            <p><strong>Intent:</strong> {message.intent}</p>
            <p><strong>A:</strong> {message.answer}</p>
          </div>
        ))}
      </div>

      <form onSubmit={handleSubmit} className="chat-form">
        <input
          type="text"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Ask a question"
        />
        <button type="submit" disabled={loading}>
          {loading ? 'Sending...' : 'Send'}
        </button>
      </form>
    </div>
  );
}

export default ChatPanel;
