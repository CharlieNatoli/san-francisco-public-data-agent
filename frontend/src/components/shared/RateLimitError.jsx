import React from 'react';

const RateLimitError = ({ rateLimitData }) => {
  console.log('🚦 RateLimitError props rateLimitData:', rateLimitData);
  console.log('🚦 RateLimitError typeof rateLimitData:', typeof rateLimitData);
  console.log('🚦 RateLimitError Object.keys(rateLimitData || {}):', Object.keys(rateLimitData || {}));
  
  const { 
    ip_address, 
    daily_limit, 
    current_count,
    remaining,
    reset_time,
    first_request_at,
    endpoint
  } = rateLimitData || {};

  // Determine if this is for query database or main chat
  const isQueryDatabase = endpoint === 'query_database';
  const limitType = isQueryDatabase ? 'database queries' : 'questions';

  console.log('🚦 Destructured values:', {
    ip_address,
    daily_limit,
    current_count,
    remaining,
    reset_time,
    first_request_at
  });

  return (
    <div className="message-element tool-result">
      <div className="message-header message-header--error">
        <span>🚦</span>
        Rate Limit Reached
      </div>
      <div className="message-content message-content--error">
        <p>
          You've used <strong>{current_count || daily_limit || (isQueryDatabase ? 5 : 2)}</strong> of your <strong>{daily_limit || (isQueryDatabase ? 5 : 2)}</strong> daily {limitType}.
        </p>
        <p>
          Your limit will reset <strong>{reset_time || ''}</strong>.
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