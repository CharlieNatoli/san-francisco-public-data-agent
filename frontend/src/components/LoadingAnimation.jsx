import React from 'react';

const SFLoadingAnimation = () => {
  const emojis = ['🌉', '🦭', '🚋', '☀️', '🦜', '🌁'];
  
  // Custom wave animation keyframes
  const waveAnimation = (delay) => ({
    animation: `wave 1.4s ease-in-out infinite`,
    animationDelay: `${delay}s`,
  });
  
  return (
    <div className="flex flex-col items-center justify-center min-h-screen bg-gradient-to-br from-blue-50 to-orange-50">
      {/* Add custom CSS for wave animation */}
      <style>{`
        @keyframes wave {
          0%, 100% {
            transform: translateY(0px) scale(1);
          }
          25% {
            transform: translateY(-20px) scale(1.1);
          }
          75% {
            transform: translateY(5px) scale(0.95);
          }
        }
        
        @keyframes shimmer {
          0% {
            background-position: -200% center;
          }
          100% {
            background-position: 200% center;
          }
        }
      `}</style>
      
      {/* Main emoji wave animation */}
      <div className="flex items-center space-x-4 mb-8">
        {emojis.map((emoji, index) => (
          <span
            key={index}
            className="text-6xl inline-block cursor-pointer hover:scale-125 transition-transform duration-200"
            style={{ ...waveAnimation(index * 0.12), display: 'inline-block' }}
          >
            {emoji}
          </span>
        ))}
      </div>
      
      {/* Loading text with shimmer */}
      <div className="text-center">
        <p 
          className="text-gray-700 text-xl font-semibold bg-gradient-to-r from-gray-700 via-blue-600 to-gray-700 bg-clip-text text-transparent bg-[length:200%_auto]"
          style={{
            animation: 'shimmer 3s linear infinite',
            backgroundSize: '200% auto',
          }}
        >
          Analyzing San Francisco data
        </p>
      </div>
    </div>
  );
};

export default SFLoadingAnimation;