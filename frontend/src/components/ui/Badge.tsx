import React from 'react';

interface BadgeProps {
  color?: 'purple' | 'green' | 'yellow' | 'red' | 'blue' | 'neutral';
  title?: string;
  className?: string;
  children: React.ReactNode;
}

export const Badge: React.FC<BadgeProps> = ({
  color = 'neutral',
  title,
  className = '',
  children,
}) => {
  let badgeClass = 'badge';
  if (color && color !== 'purple' && color !== 'neutral') {
    badgeClass = `badge badge-${color}`;
  }

  return (
    <span className={`${badgeClass} ${className}`} title={title}>
      {children}
    </span>
  );
};
export default Badge;
