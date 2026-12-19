import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api/client.js";
import TopBar from "./components/TopBar.jsx";
import Sidebar from "./components/Sidebar.jsx";
import ChatWindow from "./components/ChatWindow.jsx";
import MemoryPanel from "./components/MemoryPanel.jsx";

export default function App() {
  const [health, setHealth] = useState(null);
  const [memoryMode, setMemoryMode] = useState("on");

  const [customers, setCustomers] = useState([]);
  const [selectedCustomerId, setSelectedCustomerId] = useState(null);
  const [tickets, setTickets] = useState([]);
  const [selectedTicketId, setSelectedTicketId] = useState(null);
  const [messages, setMessages] = useState([]);

  const [activityLogs, setActivityLogs] = useState([]);
  const [selectedRecalled, setSelectedRecalled] = useState([]);
  const [storedMemories, setStoredMemories] = useState([]);
  const [loadingMemories, setLoadingMemories] = useState(false);
  const [reflectResult, setReflectResult] = useState(null);
  const [reflecting, setReflecting] = useState(false);

  const [sending, setSending] = useState(false);
  const [errorBanner, setErrorBanner] = useState("");

  const selectedCustomer = customers.find((c) => c.id === selectedCustomerId) || null;
  const selectedTicket = tickets.find((t) => t.id === selectedTicketId) || null;

  const refreshCustomers = useCallback(async () => {
    const list = await api.listCustomers();
    setCustomers(list);
    return list;
  }, []);

  const loadCustomerContext = useCallback(async (customerId) => {
    if (!customerId) return;
    const [detail, logs] = await Promise.all([
      api.getCustomer(customerId),
      api.listMemoryActivity(customerId, 50),
    ]);
    const custTickets = detail.tickets || [];
    setTickets(custTickets);
    setActivityLogs(logs);
    setStoredMemories([]);
    setReflectResult(null);
    setSelectedRecalled([]);
    if (custTickets.length > 0) {
      setSelectedTicketId(custTickets[0].id);
    } else {
      setSelectedTicketId(null);
      setMessages([]);
    }
  }, []);

  useEffect(() => {
    async function bootstrap() {
      try {
        const [h, list] = await Promise.all([api.health(), api.listCustomers()]);
        setHealth(h);
        setCustomers(list);
        if (list.length > 0) {
          setSelectedCustomerId(list[0].id);
          await loadCustomerContext(list[0].id);
        }
      } catch (err) {
        setErrorBanner(`Backend connection error: ${err.message}`);
      }
    }
    bootstrap();
  }, [loadCustomerContext]);

  useEffect(() => {
    async function loadMessages() {
      if (!selectedTicketId) {
        setMessages([]);
        return;
      }
      try {
        const list = await api.listMessages(selectedTicketId);
        setMessages(list);
        const lastAgent = [...list].reverse().find((m) => m.role === "agent" && m.recalled?.length);
        setSelectedRecalled(lastAgent ? lastAgent.recalled : []);
      } catch (err) {
        setErrorBanner(err.message);
      }
    }
    loadMessages();
  }, [selectedTicketId]);

  async function handleSelectCustomer(customerId) {
    setErrorBanner("");
    setSelectedCustomerId(customerId);
    try {
      await loadCustomerContext(customerId);
    } catch (err) {
      setErrorBanner(err.message);
    }
  }

  async function handleCreateCustomer(payload) {
    const created = await api.createCustomer(payload);
    await refreshCustomers();
    setSelectedCustomerId(created.id);
    await loadCustomerContext(created.id);
  }

  async function handleNewTicket() {
    if (!selectedCustomerId) return;
    setErrorBanner("");
    try {
      const created = await api.createTicket(selectedCustomerId, {
        subject: "New support session",
        category: "general",
      });
      await refreshCustomers();
      const detail = await api.getCustomer(selectedCustomerId);
      setTickets(detail.tickets || []);
      setSelectedTicketId(created.id);
      setMessages([]);
      setSelectedRecalled([]);
    } catch (err) {
      setErrorBanner(err.message);
    }
  }

  async function handleSendMessage(text, outcomeHint) {
    if (!selectedTicketId || !selectedCustomerId) return;
    setErrorBanner("");
    setSending(true);
    try {
      const res = await api.sendChat(selectedTicketId, {
        message: text,
        memory_mode: memoryMode,
        outcome_hint: outcomeHint,
        retain_turn: true,
      });
      setMessages((prev) => [...prev, res.customer_message, res.agent_message]);
      setSelectedRecalled(res.agent_message.recalled || []);
      if (res.activity_events?.length) {
        setActivityLogs((prev) => [...[...res.activity_events].reverse(), ...prev].slice(0, 50));
      } else {
        const logs = await api.listMemoryActivity(selectedCustomerId, 50);
        setActivityLogs(logs);
      }
      if (res.llm_error) {
        setErrorBanner(`LLM notice: ${res.llm_error}`);
      }
    } catch (err) {
      setErrorBanner(err.message);
      try {
        const logs = await api.listMemoryActivity(selectedCustomerId, 50);
        setActivityLogs(logs);
      } catch {
        // ignore secondary error
      }
    } finally {
      setSending(false);
    }
  }

  async function handleResolveTicket(status, outcome, summary) {
    if (!selectedTicketId || !selectedCustomerId) return;
    setErrorBanner("");
    try {
      const res = await api.resolveTicket(selectedTicketId, { status, outcome, summary });
      const detail = await api.getCustomer(selectedCustomerId);
      setTickets(detail.tickets || []);
      if (res.activity_event) {
        setActivityLogs((prev) => [res.activity_event, ...prev].slice(0, 50));
      }
    } catch (err) {
      setErrorBanner(err.message);
    }
  }

  async function handleLoadMemories() {
    if (!selectedCustomerId) return;
    setLoadingMemories(true);
    try {
      const res = await api.listMemories(selectedCustomerId);
      setStoredMemories(res.items || []);
      const logs = await api.listMemoryActivity(selectedCustomerId, 50);
      setActivityLogs(logs);
    } finally {
      setLoadingMemories(false);
    }
  }

  async function handleSearchMemories(query) {
    const res = await api.searchMemories(selectedCustomerId, query, "low");
    const logs = await api.listMemoryActivity(selectedCustomerId, 50);
    setActivityLogs(logs);
    return res;
  }

  async function handleReflectMemories() {
    if (!selectedCustomerId) return;
    setReflecting(true);
    try {
      const res = await api.reflectMemories(selectedCustomerId);
      setReflectResult(res);
      const logs = await api.listMemoryActivity(selectedCustomerId, 50);
      setActivityLogs(logs);
    } finally {
      setReflecting(false);
    }
  }

  async function handleDeleteMemories() {
    if (!selectedCustomerId) return;
    await api.deleteMemories(selectedCustomerId);
    setStoredMemories([]);
    setSelectedRecalled([]);
    setReflectResult(null);
    const logs = await api.listMemoryActivity(selectedCustomerId, 50);
    setActivityLogs(logs);
  }

  return (
    <div className="h-screen flex flex-col bg-slate-950 text-slate-100 overflow-hidden">
      <TopBar
        health={health}
        memoryMode={memoryMode}
        onChangeMemoryMode={setMemoryMode}
      />
      <div className="flex-1 flex min-h-0 overflow-hidden">
        <Sidebar
          customers={customers}
          selectedCustomerId={selectedCustomerId}
          onSelectCustomer={handleSelectCustomer}
          tickets={tickets}
          selectedTicketId={selectedTicketId}
          onSelectTicket={setSelectedTicketId}
          onNewTicket={handleNewTicket}
          onCreateCustomer={handleCreateCustomer}
        />
        <ChatWindow
          customer={selectedCustomer}
          ticket={selectedTicket}
          messages={messages}
          memoryMode={memoryMode}
          sending={sending}
          errorBanner={errorBanner}
          onClearError={() => setErrorBanner("")}
          onSendMessage={handleSendMessage}
          onResolveTicket={handleResolveTicket}
          onInspectMemories={setSelectedRecalled}
        />
        <MemoryPanel
          customer={selectedCustomer}
          activityLogs={activityLogs}
          selectedRecalled={selectedRecalled}
          storedMemories={storedMemories}
          loadingMemories={loadingMemories}
          reflectResult={reflectResult}
          reflecting={reflecting}
          onLoadMemories={handleLoadMemories}
          onSearchMemories={handleSearchMemories}
          onReflectMemories={handleReflectMemories}
          onDeleteMemories={handleDeleteMemories}
        />
      </div>
    </div>
  );
}
