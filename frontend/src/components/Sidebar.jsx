import { useNavigate } from "react-router-dom"


function Sidebar() {

  const navigate = useNavigate()

  return (
    <aside className="w-64 min-h-screen bg-slate-900 border-r border-slate-800 p-6">

      <div className="mb-10">

        <h1 className="text-xl font-bold text-cyan-400">
          BugDiagnose
        </h1>

        <p className="text-xs text-slate-500 mt-1">
          Intelligent Bug Analysis
        </p>

      </div>


      <nav className="space-y-2">

        <button
          onClick={() => navigate("/")}
          className="w-full text-left px-4 py-3 rounded-lg bg-cyan-500/10 text-cyan-400 hover:bg-cyan-500/20"
        >
          Dashboard
        </button>


        <button
          onClick={() => navigate("/submit-bug")}
          className="w-full text-left px-4 py-3 rounded-lg text-slate-400 hover:bg-slate-800 hover:text-white"
        >
          Submit Bug
        </button>


        <button
          onClick={() => navigate("/bug-history")}
          className="w-full text-left px-4 py-3 rounded-lg text-slate-400 hover:bg-slate-800 hover:text-white"
        >
          Bug History
        </button>

      </nav>

    </aside>
  )
}

export default Sidebar