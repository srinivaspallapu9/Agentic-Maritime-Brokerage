import React from 'react';

export type ButtonVariant =
  | 'primary'
  | 'secondary'
  | 'outline'
  | 'danger'
  | 'destructive'
  | 'tertiary'
  | 'ghost'
  | 'teal'
  | 'brass'
  | 'seagreen'
  | 'harbor';

export type ButtonSize = 'sm' | 'md' | 'lg';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = 'primary',
  size = 'md',
  loading = false,
  className = '',
  disabled,
  ...props
}) => {
  // Base styles: modest 6-8px corner radii (rounded-lg), clean alignment, visible focus ring
  const baseStyles =
    'inline-flex items-center justify-center font-medium rounded-lg transition-colors duration-150 focus:outline-none focus:ring-2 focus:ring-offset-2 select-none';

  // Disabled token: Background #E7E5DF, Text #77756F, Border #D9D7D0
  const disabledStyles =
    'disabled:bg-[#E7E5DF] disabled:text-[#77756F] disabled:border-[#D9D7D0] disabled:cursor-not-allowed disabled:shadow-none disabled:opacity-100';

  // Sizing styles
  const sizeStyles: Record<ButtonSize, string> = {
    sm: 'px-3 py-1.5 text-xs leading-4',
    md: 'px-4 py-2 text-sm leading-5',
    lg: 'px-5 py-2.5 text-base leading-6',
  };

  // Harbor Heritage Design Token Variants
  const variantStyles: Record<ButtonVariant, string> = {
    // Primary: Background #527C78, Text #FFFFFF, Hover #426965
    primary:
      'bg-[#527C78] text-white hover:bg-[#426965] border border-[#426965] focus:ring-[#527C78]',
    seagreen:
      'bg-[#527C78] text-white hover:bg-[#426965] border border-[#426965] focus:ring-[#527C78]',
    teal:
      'bg-[#527C78] text-white hover:bg-[#426965] border border-[#426965] focus:ring-[#527C78]',

    // Secondary / Outline: Background #FFFFFF, Text #243746, Border #D9D7D0, Hover #F4F2EC
    secondary:
      'bg-white text-[#243746] border border-[#D9D7D0] hover:bg-[#F4F2EC] hover:text-[#243746] hover:border-[#C2BFB6] focus:ring-[#243746]',
    outline:
      'bg-white text-[#243746] border border-[#D9D7D0] hover:bg-[#F4F2EC] hover:text-[#243746] hover:border-[#C2BFB6] focus:ring-[#243746]',

    // Destructive: Background #B5473C, Text #FFFFFF, Hover #9F382E
    danger:
      'bg-[#B5473C] text-white hover:bg-[#9F382E] border border-[#9F382E] focus:ring-[#B5473C]',
    destructive:
      'bg-[#B5473C] text-white hover:bg-[#9F382E] border border-[#9F382E] focus:ring-[#B5473C]',

    // Tertiary / Ghost: Transparent background, dark text, hover light background
    tertiary:
      'bg-transparent text-[#243746] hover:bg-[#F4F2EC] hover:text-[#243746] border border-transparent focus:ring-[#527C78]',
    ghost:
      'bg-transparent text-[#243746] hover:bg-[#F4F2EC] hover:text-[#243746] border border-transparent focus:ring-[#527C78]',

    // Heritage Brass: Background #B18A58, Text #FFFFFF, Hover #997343
    brass:
      'bg-[#B18A58] text-white hover:bg-[#997343] border border-[#997343] focus:ring-[#B18A58]',

    // Heritage Harbor Slate: Background #243746, Text #FFFFFF, Hover #1A2833
    harbor:
      'bg-[#243746] text-white hover:bg-[#1A2833] border border-[#1A2833] focus:ring-[#243746]',
  };

  return (
    <button
      className={`${baseStyles} ${sizeStyles[size]} ${variantStyles[variant]} ${disabledStyles} ${className}`}
      disabled={disabled || loading}
      {...props}
    >
      {loading && (
        <svg
          className="animate-spin -ml-1 mr-2 h-4 w-4 text-current flex-shrink-0"
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
          aria-hidden="true"
        >
          <circle
            className="opacity-25"
            cx="12"
            cy="12"
            r="10"
            stroke="currentColor"
            strokeWidth="4"
          />
          <path
            className="opacity-75"
            fill="currentColor"
            d="M4 12a8 8 0 018-8v8H4z"
          />
        </svg>
      )}
      {children}
    </button>
  );
};
