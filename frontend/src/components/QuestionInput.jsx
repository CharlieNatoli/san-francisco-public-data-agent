import React, { useState, useRef, useEffect } from 'react';

const QuestionInput = ({ onSubmit, disabled, selectedQuestion, setSelectedQuestion }) => {
  const [question, setQuestion] = useState('');
  const textareaRef = useRef(null);

  useEffect(() => {
    if (selectedQuestion) {
      setQuestion(selectedQuestion);
      setSelectedQuestion('');
    }
  }, [selectedQuestion, setSelectedQuestion]);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
    }
  }, [question]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (question.trim() && !disabled) {
      onSubmit(question.trim());
      setQuestion('');
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="input-container">
      <form className="input-form" onSubmit={handleSubmit}>
        <textarea
          ref={textareaRef}
          className="input-field"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about San Francisco public data..."
          disabled={disabled}
          rows={1}
        />
        <button 
          type="submit" 
          className="submit-button"
          disabled={disabled || !question.trim()}
        >
          {disabled ? 'Processing...' : 'Send'}
        </button>
      </form>
    </div>
  );
};

export default React.memo(QuestionInput);