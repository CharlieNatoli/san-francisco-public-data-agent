import React from 'react';

const RateLimitError = ({ rateLimitData }) => {
  const { 
    ip_address, 
    daily_limit, 
    current_count,
    remaining,
    reset_time,
    first_request_at
  } = rateLimitData || {};

  // Format reset time for better display
  const formatResetTime = (resetTime) => {
    if (!resetTime) return 'midnight UTC';
    
    try {
      const resetDate = new Date(resetTime);
      const now = new Date();
      
      // If it's tomorrow, show relative time
      const tomorrow = new Date(now);
      tomorrow.setDate(tomorrow.getDate() + 1);
      tomorrow.setHours(0, 0, 0, 0);
      
      if (resetDate.getTime() === tomorrow.getTime()) {
        return 'tomorrow at midnight';
      }
      
      // Otherwise show the full time
      return resetDate.toLocaleString('en-US', {
        timeZone: 'UTC',
        year: 'numeric',
        month: 'short', 
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        timeZoneName: 'short'
      });
    } catch (e) {
      return resetTime; // Fallback to raw time
    }
  };

  return (
    <div className="message-element tool-result">
      <div className="message-header message-header--error">
        <span>🚦</span>
        Rate Limit Reached
      </div>
      <div className="message-content message-content--error">
        <p>
          You've used <strong>{current_count || daily_limit || 2}</strong> of your <strong>{daily_limit || 2}</strong> daily questions.
        </p>
        <p>
          Your limit will reset <strong>{formatResetTime(reset_time)}</strong>.
        </p>
        <p>
          Thank you for trying out the SF Open Data Analysis Bot! 
          This limit helps ensure fair access for all users during the beta period.
        </p>
      </div>
    </div>
  );
};

export default React.memo(RateLimitError);