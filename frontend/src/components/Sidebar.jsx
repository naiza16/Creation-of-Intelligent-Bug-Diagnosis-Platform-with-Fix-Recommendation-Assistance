import { NavLink } from "react-router-dom"
import { initials, usePrefs } from "../prefs"
import {
  LayoutDashboard, PlusCircle, FileText, History, Bot,
  Database, BarChart3, FlaskConical, Settings, UserRound,
} from "lucide-react"

const links = [
  { name: "Dashboard", path: "/", icon: LayoutDashboard },
  { name: "New bug", path: "/submit-bug", icon: PlusCircle },
  { name: "Diagnosis report", path: "/report", icon: FileText },
  { name: "History", path: "/bug-history", icon: History },
  { name: "Agents", path: "/agents", icon: Bot },
  { name: "Knowledge base", path: "/knowledge", icon: Database },
  { name: "Patterns", path: "/analytics", icon: BarChart3 },
  { name: "Accuracy tests", path: "/testing", icon: FlaskConical },
  { name: "Settings", path: "/settings", icon: Settings },
]

export default function Sidebar({ hasReport }) {
  const { profile } = usePrefs()

  return (
    <aside className="side">
      <b className="brand">BugSense</b>
      <nav aria-label="Main navigation">
        {links.map(({ name, path, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === "/"}
            className={({ isActive }) => `side-link ${isActive ? "on" : ""}`}
          >
            <Icon size={18} aria-hidden="true" />
            <span>{name}</span>
            {path === "/report" && hasReport && <i className="dot" />}
          </NavLink>
        ))}
      </nav>
      <NavLink
        to="/profile"
        className={({ isActive }) => `me ${isActive ? "on" : ""}`}
      >
        <span className="av2">{initials(profile.full_name)}</span>
        <span>
          {profile.full_name || "Your profile"}
          <br />
          <small>{profile.team || profile.role || "Add your details"}</small>
        </span>
        <UserRound size={15} aria-hidden="true" />
      </NavLink>
    </aside>
  )
}
