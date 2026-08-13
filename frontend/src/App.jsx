import React, { useState, useEffect, useRef } from 'react';
import Header from './components/Header';
import ControlRail from './components/ControlRail';
import CommandDeck from './components/CommandDeck';
import VoiceVisualizer from './components/VoiceVisualizer';
import ChatContainer from './components/ChatContainer';
import DesktopPanel from './components/DesktopPanel';
import WindowsPanel from './components/WindowsPanel';
import SkillPanel from './components/SkillPanel';
import MemoryViewer from './components/MemoryViewer';
import KnowledgePanel from './components/KnowledgePanel';
import HomeAutomationPanel from './components/HomeAutomationPanel';
import AlexaBridgePanel from './components/AlexaBridgePanel';
import SystemStatus from './components/SystemStatus';
import { VoiceController, VOICE_STATES } from './utils/VoiceController';

export default function App() {
  const [health, setHealth] = useState(null);
  const [plugins, setPlugins] = useState([]);
  const [facts, setFacts] = useState([]);
  const [sysStats, setSysStats] = useState(null);
  const [messages, setMessages] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  
  // Voice Engine States
  const [voiceEnabled, setVoiceEnabled] = useState(true); // Default Voice Output ON
  const [voiceState, setVoiceState] = useState(VOICE_STATES.IDLE);
  const [micVolume, setMicVolume] = useState(0);
  const [availableVoices, setAvailableVoices] = useState([]);
  const [selectedVoice, setSelectedVoice] = useState('Samantha');

  const wsRef = useRef(null);
  const voiceControllerRef = useRef(null);

  // Load available voices from browser & backend
  const loadVoices = async () => {
    let voiceList = [];
    if ('speechSynthesis' in window) {
      const browserVoices = window.speechSynthesis.getVoices();
      if (browserVoices.length > 0) {
        voiceList = browserVoices.map(v => ({
          name: v.name.includes("Samantha") || v.name.includes("Victoria") ? `${v.name} (Female)` : v.name,
          raw_name: v.name,
          lang: v.lang
        }));
      }
    }

    if (voiceList.length === 0) {
      try {
        const resVoices = await fetch('/api/voice/voices');
        if (resVoices.ok) {
          const dataVoices = await resVoices.json();
          voiceList = dataVoices.voices || [];
        }
      } catch (e) {}
    }

    setAvailableVoices(voiceList);
  };

  useEffect(() => {
    loadVoices();
    if ('speechSynthesis' in window) {
      window.speechSynthesis.onvoiceschanged = loadVoices;
    }
  }, []);

  // Fetch health, plugins, memory
  const fetchData = async () => {
    try {
      const resHealth = await fetch('/api/health');
      if (resHealth.ok) {
        const dataHealth = await resHealth.json();
        setHealth(dataHealth);
      }

      const resPlugins = await fetch('/api/plugins');
      if (resPlugins.ok) {
        const dataPlugins = await resPlugins.json();
        setPlugins(dataPlugins.plugins || []);
      }

      const resMemory = await fetch('/api/memory');
      if (resMemory.ok) {
        const dataMemory = await resMemory.json();
        setFacts(dataMemory.facts || []);
        if (dataMemory.history && dataMemory.history.length > 0) {
          setMessages(dataMemory.history);
        }
      }

      const resStats = await fetch('/api/plugins/execute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tool_name: 'apps_sys_stats', args: {} })
      });
      if (resStats.ok) {
        const dataStats = await resStats.json();
        if (dataStats.success) setSysStats(dataStats);
      }
    } catch (e) {
      console.warn("Failed to connect to Nova backend:", e);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, []);

  // Initialize VoiceController
  useEffect(() => {
    voiceControllerRef.current = new VoiceController(
      (newState) => setVoiceState(newState),
      (capturedPrompt) => handleSendMessage(capturedPrompt),
      () => handleInterrupt(),
      (vol) => setMicVolume(vol)
    );

    return () => {
      if (voiceControllerRef.current) voiceControllerRef.current.stopListening();
    };
  }, []);

  // Toggle Hands-Free Voice Listening
  const toggleVoiceMode = () => {
    const nextState = !voiceEnabled;
    setVoiceEnabled(nextState);
    if (voiceControllerRef.current) {
      if (nextState) {
        voiceControllerRef.current.startListening();
      } else {
        voiceControllerRef.current.stopListening();
      }
    }
  };

  // Instant Interrupt Handler
  const handleInterrupt = async () => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    try {
      await fetch('/api/voice/stop', { method: 'POST' });
    } catch (e) {}

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'interrupt' }));
    }
    if (voiceControllerRef.current) {
      voiceControllerRef.current.setSpeakingState(false);
    }
  };

  // WebSocket Connection
  useEffect(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/chat`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => console.log("Connected to Nova neural WebSocket stream.");
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'status') {
        setIsStreaming(true);
      } else if (data.type === 'tool_result') {
        setMessages(prev => {
          const updated = [...prev];
          if (updated.length > 0) {
            updated[updated.length - 1].toolResult = data;
          }
          return updated;
        });
      } else if (data.type === 'chunk') {
        setIsStreaming(true);
        setMessages(prev => {
          const updated = [...prev];
          const lastIndex = updated.length - 1;
          if (lastIndex >= 0 && updated[lastIndex].role === 'assistant') {
            updated[lastIndex] = {
              ...updated[lastIndex],
              content: updated[lastIndex].content + data.content
            };
          } else {
            updated.push({ role: 'assistant', content: data.content });
          }
          return updated;
        });
      } else if (data.type === 'done') {
        setIsStreaming(false);
        setMessages(prev => {
          const lastMsg = prev[prev.length - 1];
          if (lastMsg && lastMsg.role === 'assistant') {
            speakResponse(lastMsg.content);
          }
          return prev;
        });
      }
    };

    return () => ws.close();
  }, [voiceEnabled, selectedVoice]);

  // Robust Dual-Engine Speech Output (Browser WebSpeech + Backend macOS Say Fallback)
  const speakResponse = async (text) => {
    const cleanText = text.replace(/[*_#`~[\]()]/g, '').substring(0, 400);

    if (voiceControllerRef.current) {
      voiceControllerRef.current.setSpeakingState(true, cleanText);
    }

    let spokeViaBrowser = false;

    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      window.speechSynthesis.resume();

      const utterance = new SpeechSynthesisUtterance(cleanText);
      const voices = window.speechSynthesis.getVoices();
      const targetName = selectedVoice.split(' ')[0].toLowerCase();
      
      let chosenVoice = voices.find(v => v.name.toLowerCase().includes(targetName));
      if (!chosenVoice) {
        chosenVoice = voices.find(v => 
          v.name.includes("Samantha") || 
          v.name.includes("Victoria") || 
          v.name.includes("Karen") || 
          v.name.includes("Zira") ||
          v.name.toLowerCase().includes("female")
        );
      }

      if (chosenVoice) utterance.voice = chosenVoice;
      utterance.rate = 1.0;

      utterance.onstart = () => {
        spokeViaBrowser = true;
        console.log("🔊 Browser Speech Synthesis playing:", cleanText);
      };

      utterance.onend = () => {
        if (voiceControllerRef.current) voiceControllerRef.current.setSpeakingState(false);
      };

      utterance.onerror = () => {
        if (voiceControllerRef.current) voiceControllerRef.current.setSpeakingState(false);
      };

      window.speechSynthesis.speak(utterance);
    }

    // Backend macOS `say` fallback trigger
    try {
      const voiceToUse = selectedVoice.split(' ')[0];
      await fetch('/api/voice/speak', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: cleanText, voice: voiceToUse })
      });
    } catch (e) {
      console.warn("Backend TTS fetch notice:", e);
    }

    setTimeout(() => {
      if (voiceControllerRef.current) voiceControllerRef.current.setSpeakingState(false);
    }, 4000);
  };

  const handleSendMessage = (text) => {
    if (!text.trim()) return;
    const newMsg = { role: 'user', content: text };
    setMessages(prev => [...prev, newMsg]);
    setIsStreaming(true);

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'message', message: text, session_id: 'default' }));
    }
  };

  const handleSaveFact = async (key, value, category) => {
    try {
      const res = await fetch('/api/memory/facts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ key, value, category })
      });
      if (res.ok) fetchData();
    } catch (e) {
      console.error("Error saving fact:", e);
    }
  };

  const handleExecuteSkill = async (toolName, args = {}) => {
    setIsStreaming(true);
    try {
      const response = await fetch('/api/plugins/execute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tool_name: toolName, args })
      });
      const result = await response.json();
      const content = result.success
        ? result.message || result.stdout || `Completed ${toolName}.`
        : result.error || result.note || `Could not complete ${toolName}.`;
      setMessages(prev => [...prev, { role: 'assistant', content, toolResult: { tool_name: toolName, result } }]);
    } catch (error) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `Could not reach Nova to run ${toolName}: ${error.message}`
      }]);
    } finally {
      setIsStreaming(false);
    }
  };

  // Global Escape key listener for instant voice termination
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        handleInterrupt();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  return (
    <main className="nova-desktop">
      <ControlRail />
      <section className="desktop-content">
      <Header 
        systemHealth={health} 
        voiceEnabled={voiceEnabled} 
        toggleVoice={toggleVoiceMode}
        voices={availableVoices}
        selectedVoice={selectedVoice}
        onSelectVoice={(v) => setSelectedVoice(v)}
        onTestVoice={() => speakResponse("Hello Nitish, Nova voice engine is online.")}
      />

      <CommandDeck health={health} stats={sysStats} onExecuteSkill={handleExecuteSkill} />
      <div className="workspace-grid" id="device-controls">
        {/* Left Main Interface */}
        <section className="command-column">
          <VoiceVisualizer 
            voiceState={voiceState} 
            statusText={isStreaming ? "NOVA PROCESSING NEURAL INTENT..." : null}
            micVolume={micVolume}
            onOrbClick={() => voiceControllerRef.current?.triggerPushToTalk()}
            onStopClick={handleInterrupt}
          />
          <ChatContainer 
            messages={messages} 
            onSendMessage={handleSendMessage}
            isStreaming={isStreaming}
            onMicClick={() => voiceControllerRef.current?.triggerPushToTalk()}
            isListening={voiceState === VOICE_STATES.RECORDING_PROMPT || voiceState === VOICE_STATES.WAKE_ACTIVE}
          />
        </section>

        {/* Right Sidebar Control HUD */}
        <aside className="sidebar-stack" id="knowledge-base">
          <DesktopPanel onExecuteSkill={handleExecuteSkill} />
          <WindowsPanel onExecuteSkill={handleExecuteSkill} />
          <HomeAutomationPanel onExecuteSkill={handleExecuteSkill} />
          <AlexaBridgePanel />
          <KnowledgePanel />
          <div id="telemetry"><SystemStatus health={health} stats={sysStats} /></div>
          <SkillPanel plugins={plugins} onExecuteSkill={handleExecuteSkill} />
          <MemoryViewer facts={facts} onSaveFact={handleSaveFact} />
        </aside>
      </div>
      </section>
    </main>
  );
}
