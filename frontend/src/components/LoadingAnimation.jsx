import React from 'react';

const SFLoadingAnimation = () => {
  const emojis = ['🌁', '🦭',  '🦜',  '🚋'];
  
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
            transform: translateY(-10px) scale(1.05);
          }
          75% {
            transform: translateY(3px) scale(0.975);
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

        /* Jump without size change for text */
        @keyframes jump {
          0%, 100% {
            transform: translateY(0px) scale(1);
          }
          25% {
            transform: translateY(-10px) scale(1);
          }
          75% {
            transform: translateY(3px) scale(1);
          }
        }
      `}</style>
      
      {/* Main emoji wave animation + inline text */}
      <div className="flex items-center" style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
        {emojis.map((emoji, index) => (
          <span
            key={index}
            className="text-6xl inline-block cursor-pointer hover:scale-110 transition-transform duration-200"
            style={{ 
              ...waveAnimation(index * 0.12), 
              display: 'inline-block',
              fontSize: '28px',
              transformOrigin: 'bottom center'
            }}
          >
            {emoji}
          </span>
        ))}
      </div>
    </div>
  );
};

export default SFLoadingAnimation;