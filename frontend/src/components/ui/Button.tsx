import { cn } from "@/lib/utils";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "ghost" | "danger";
  size?: "sm" | "md";
}

export default function Button({ variant = "primary", size = "md", className, children, ...props }: ButtonProps) {
  return (
    <button
      {...props}
      className={cn(
        "rounded font-medium transition-colors focus:outline-none disabled:opacity-50",
        size === "sm" ? "px-2 py-1 text-xs" : "px-3 py-1.5 text-sm",
        variant === "primary" && "bg-blue-600 hover:bg-blue-700 text-white",
        variant === "ghost" && "bg-transparent hover:bg-white/10 text-[var(--text-muted)] hover:text-white border border-[var(--border)]",
        variant === "danger" && "bg-red-600/20 hover:bg-red-600/40 text-red-400 border border-red-600/30",
        className
      )}
    >
      {children}
    </button>
  );
}
