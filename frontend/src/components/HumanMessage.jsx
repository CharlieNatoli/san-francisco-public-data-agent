import React from 'react';

const HumanMessage = ({ content }) => {
  return (
    <div className="message-element human-message">
      {content}
    </div>
  );
};

export default HumanMessage;