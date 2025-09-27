import React, { useState, useEffect } from 'react';

const CollapseExpandAllButton = ({ messages }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const [hasCollapsibleElements, setHasCollapsibleElements] = useState(false);

  useEffect(() => {
    // Check if there are any collapsible elements (AI thinking, tool calls, tool results)
    const hasCollapsible = messages.some(message => 
      message.type === 'ai' || message.type === 'tool_call' || message.type === 'tool_result'
    );
    setHasCollapsibleElements(hasCollapsible);
  }, [messages]);

  const handleToggle = () => {
    const newExpandedState = !isExpanded;
    setIsExpanded(newExpandedState);

    // Dispatch custom event to all collapsible components
    window.dispatchEvent(new CustomEvent('toggleAllCollapsible', {
      detail: { expand: newExpandedState }
    }));
  };

  // Don't render if there are no collapsible elements
  if (!hasCollapsibleElements) {
    return null;
  }

  return (
    <button
      className="collapse-expand-all-button"
      onClick={handleToggle}
      title={isExpanded ? "Collapse AI Work" : "Expand AI Work"}
    >
      <span style={{ marginRight: '4px' }}>
        {isExpanded ? '▼' : '▶'}
      </span>
      {isExpanded ? 'Collapse AI Work' : 'Expand AI Work'}
    </button>
  );
};

export default CollapseExpandAllButton;