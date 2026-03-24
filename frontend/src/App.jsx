import { useState } from 'react';
import ChatPanel from './components/ChatPanel';
import SampleGraphPanel from './components/SampleGraphPanel';

function App() {
  const [messages, setMessages] = useState([]);

  return (
    <div className="app-shell">
      <div className="panel chat-panel">
        <h1>Chat</h1>
        <ChatPanel messages={messages} setMessages={setMessages} />
      </div>

      <div className="panel graph-panel">
        <h1>Graph</h1>
        <SampleGraphPanel />
      </div>
    </div>
  );
}

export default App;
