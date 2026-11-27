import { Moon, PanelLeftClose, PanelLeftOpen, Sparkles, Sun } from 'lucide-react'

export default function Header({ open, onToggle, theme, onToggleTheme, title }) {
  const nextTheme = theme === 'dark' ? 'light' : 'dark'
  return <header className="topbar">
    <button className="icon-button sidebar-toggle" onClick={onToggle} aria-label={open ? 'Hide sidebar' : 'Show sidebar'}>{open ? <PanelLeftClose size={18} /> : <PanelLeftOpen size={18} />}</button>
    <div className="topbar-title"><span className="breadcrumb-muted">DocGPT</span><span className="crumb-sep">/</span><strong>{title}</strong></div>
    <div className="topbar-actions"><div className="topbar-status"><span className="online-dot" /> Local AI <span className="status-sep">·</span> <Sparkles size={14} /> Private</div>
      <button className="theme-toggle" onClick={onToggleTheme} aria-label={`Switch to ${nextTheme} theme`} title={`Switch to ${nextTheme} theme`}>{theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}<span>{nextTheme}</span></button>
    </div>
  </header>
}
