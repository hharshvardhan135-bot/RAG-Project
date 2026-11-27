import { useEffect, useMemo, useState } from "react";
import {
  BrowserRouter,
  NavLink,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import { LayoutDashboard, MessageSquareText } from "lucide-react";
import { ChatProvider, useChatContext } from "./context/ChatContext";
import { useDocuments } from "./hooks/useDocuments";
import Sidebar from "./components/layout/Sidebar";
import Header from "./components/layout/Header";
import Dashboard from "./pages/Dashboard";
import ChatPage from "./pages/ChatPage";
import "./index.css";

function Workspace() {
  const chat = useChatContext();
  const docs = useDocuments();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [theme, setTheme] = useState(() => localStorage.getItem("docgpt-theme") || "dark");
  const [selectedIds, setSelectedIds] = useState([]);
  const navigate = useNavigate();
  const location = useLocation();
  const page = location.pathname === "/chat" ? "chat" : "dashboard";
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("docgpt-theme", theme);
  }, [theme]);
  const readyDocs = useMemo(
    () => docs.documents.filter((d) => d.status === "ready"),
    [docs.documents],
  );
  useEffect(() => {
    setSelectedIds((current) =>
      current.length
        ? current.filter((id) => readyDocs.some((doc) => doc.id === id))
        : readyDocs.map((doc) => doc.id),
    );
  }, [readyDocs]);
  const upload = async (file, progress) => {
    const doc = await docs.upload(file, progress);
    setSelectedIds((ids) => [...new Set([...ids, doc.id])]);
    return doc;
  };
  const remove = async (doc) => {
    if (
      !window.confirm(
        `Delete ${doc.filename}? Its indexed content will also be removed.`,
      )
    )
      return;
    try {
      await docs.remove(doc.id);
      setSelectedIds((ids) => ids.filter((id) => id !== doc.id));
    } catch (e) {
      docs.refresh();
      chat.setError(e.message);
    }
  };
  const startChat = () => {
    chat.newChat();
    navigate("/chat");
  };
  const openSession = async (id) => {
    await chat.openSession(id);
    navigate("/chat");
  };
  const send = (question) =>
    chat.send(
      question,
      selectedIds.filter((id) => readyDocs.some((d) => d.id === id)),
    );
  return (
    <div className="app-shell">
      <Sidebar
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        documents={readyDocs}
        sessions={chat.sessions}
        activeSession={chat.sessionId}
        onNewChat={startChat}
        onOpenSession={openSession}
        onDeleteSession={chat.removeSession}
        onDeleteDocument={remove}
        onUpload={() => navigate("/")}
      />
      <main className={`main-shell ${sidebarOpen ? "with-sidebar" : ""}`}>
        <Header
          open={sidebarOpen}
          onToggle={() => setSidebarOpen(!sidebarOpen)}
          theme={theme}
          onToggleTheme={() => setTheme((value) => value === "dark" ? "light" : "dark")}
          title={page === "chat" ? "Chat" : "Overview"}
        />
        <nav className="mobile-nav">
          <NavLink to="/" end>
            <LayoutDashboard size={16} /> Overview
          </NavLink>
          <NavLink to="/chat">
            <MessageSquareText size={16} /> Chat
          </NavLink>
        </nav>
        <Routes>
          <Route
            path="/"
            element={
              <Dashboard
                documents={readyDocs}
                onUpload={upload}
                onDelete={remove}
                onStartChat={startChat}
                error={docs.error}
                onDismissError={() => docs.refresh()}
              />
            }
          />
          <Route
            path="/chat"
            element={
              <ChatPage
                messages={chat.messages}
                sending={chat.sending}
                error={chat.error}
                onDismissError={() => chat.setError("")}
                onSend={send}
                onStop={chat.stop}
                onUpload={upload}
                documents={readyDocs}
                selectedIds={selectedIds}
                onToggleDocument={(id) =>
                  setSelectedIds((ids) =>
                    ids.includes(id)
                      ? ids.filter((x) => x !== id)
                      : [...ids, id],
                  )
                }
              />
            }
          />
        </Routes>
      </main>
    </div>
  );
}
export default function App() {
  return (
    <BrowserRouter>
      <ChatProvider>
        <Workspace />
      </ChatProvider>
    </BrowserRouter>
  );
}
