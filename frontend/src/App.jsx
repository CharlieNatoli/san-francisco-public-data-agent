import React from 'react';
import { ChatProvider } from './context/ChatContext';
import ChatContainer from './components/ChatContainer';
import './styles/global.css';

function App() {
  return (
    <ChatProvider>
      <ChatContainer />
    </ChatProvider>
  );
}

export default App;