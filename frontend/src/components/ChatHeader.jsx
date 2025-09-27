import React from 'react';
import CollapseExpandAllButton from './CollapseExpandAllButton';

const ChatHeader = ({ messages }) => {
  return (
    <div className="chat-header">
      <div className="chat-header-inner">
        <div className="chat-header-content">
          <div className="chat-header-title">
            <span className="chat-header-icon">🌁</span>
            <span className="chat-header-text">San Francisco Public Data Agent</span>
          </div>
          <div className="chat-header-subtitle">
            Query and analyze public datasets from the City of San Francisco
          </div>
        </div>
        <div className="chat-header-controls">
          <CollapseExpandAllButton messages={messages} />
        </div>
      </div>
    </div>
  );
};

export default ChatHeader;