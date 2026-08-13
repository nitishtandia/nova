export const VOICE_STATES = {
  IDLE: 'IDLE',
  PASSIVE_LISTEN: 'PASSIVE_LISTEN',
  WAKE_ACTIVE: 'WAKE_ACTIVE',
  RECORDING_PROMPT: 'RECORDING_PROMPT',
  NOVA_SPEAKING: 'NOVA_SPEAKING'
};

const INTERRUPT_KEYWORDS = ["stop", "mute", "shut up", "be quiet", "quiet", "pause", "cancel", "hold on", "nova stop"];

export class VoiceController {
  constructor(onStateChange, onTranscript, onInterrupt, onVolumeChange) {
    this.onStateChange = onStateChange;
    this.onTranscript = onTranscript;
    this.onInterrupt = onInterrupt;
    this.onVolumeChange = onVolumeChange;

    this.state = VOICE_STATES.IDLE;
    this.recognition = null;
    this.isListening = false;
    this.wakeWord = 'nova';
    this.silenceTimer = null;
    this.activeTranscript = '';
    this.currentNovaText = '';
    
    // Web Audio Volume Meter
    this.audioContext = null;
    this.analyser = null;
    this.mediaStream = null;
    this.volumeInterval = null;

    this.initRecognition();
    this.initAudioMeter();
  }

  async initAudioMeter() {
    try {
      this.mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
      const source = this.audioContext.createMediaStreamSource(this.mediaStream);
      this.analyser = this.audioContext.createAnalyser();
      this.analyser.fftSize = 256;
      source.connect(this.analyser);

      const dataArray = new Uint8Array(this.analyser.frequencyBinCount);
      this.volumeInterval = setInterval(() => {
        if (this.analyser) {
          this.analyser.getByteFrequencyData(dataArray);
          let sum = 0;
          let maxVal = 0;
          for (let i = 0; i < dataArray.length; i++) {
            sum += dataArray[i];
            if (dataArray[i] > maxVal) maxVal = dataArray[i];
          }
          const volumePercent = Math.min(Math.round((maxVal / 255) * 100), 100);

          if (this.onVolumeChange) this.onVolumeChange(volumePercent);
        }
      }, 100);
    } catch (e) {
      console.warn("Could not initialize microphone volume meter:", e);
    }
  }

  initRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      console.warn("Web Speech Recognition API is not supported in this browser.");
      return;
    }

    this.recognition = new SpeechRecognition();
    this.recognition.continuous = true;
    this.recognition.interimResults = true;
    this.recognition.lang = 'en-US';

    this.recognition.onstart = () => {
      this.isListening = true;
    };

    this.recognition.onresult = (event) => {
      let interimTranscript = '';
      let finalTranscript = '';

      for (let i = event.resultIndex; i < event.results.length; ++i) {
        if (event.results[i].isFinal) {
          finalTranscript += event.results[i][0].transcript;
        } else {
          interimTranscript += event.results[i][0].transcript;
        }
      }

      const currentText = (finalTranscript || interimTranscript).trim().toLowerCase();
      if (!currentText) return;

      // --- KEYWORD INTERRUPT CHECK WHEN NOVA IS SPEAKING ---
      if (this.state === VOICE_STATES.NOVA_SPEAKING) {
        const isExplicitInterrupt = INTERRUPT_KEYWORDS.some(kw => currentText.includes(kw));

        if (isExplicitInterrupt) {
          console.log("🎤 Explicit Keyword Interrupt Detected ('stop'/'mute')!");
          if (this.onInterrupt) this.onInterrupt();
          this.playWakeChime();
          this.setState(VOICE_STATES.PASSIVE_LISTEN);
          return;
        }
        return;
      }

      // --- REGULAR WAKE-WORD & PROMPT HANDLING ---
      if (this.state === VOICE_STATES.PASSIVE_LISTEN) {
        if (currentText.includes(this.wakeWord) || currentText.includes('hey nova')) {
          this.setState(VOICE_STATES.WAKE_ACTIVE);
          this.playWakeChime();
          const wakeMatch = currentText.split(this.wakeWord)[1] || '';
          if (wakeMatch.trim().length > 0) {
            this.handlePromptInput(wakeMatch.trim());
          } else {
            this.setState(VOICE_STATES.RECORDING_PROMPT);
          }
        }
      } else if (this.state === VOICE_STATES.RECORDING_PROMPT || this.state === VOICE_STATES.WAKE_ACTIVE) {
        if (currentText.length > 0) {
          this.setState(VOICE_STATES.RECORDING_PROMPT);
          this.handlePromptInput(currentText);
        }
      }
    };

    this.recognition.onerror = (event) => {
      console.warn("Speech recognition notice:", event.error);
    };

    this.recognition.onend = () => {
      this.isListening = false;
      if (this.state !== VOICE_STATES.IDLE) {
        try { this.recognition.start(); } catch (e) {}
      }
    };
  }

  handlePromptInput(text) {
    this.activeTranscript = text;
    if (this.silenceTimer) clearTimeout(this.silenceTimer);

    // Silence detection: 1.5s silence -> submit prompt
    this.silenceTimer = setTimeout(() => {
      if (this.activeTranscript.length > 0) {
        const promptToSend = this.activeTranscript;
        this.activeTranscript = '';
        if (this.onTranscript) this.onTranscript(promptToSend);
        this.setState(VOICE_STATES.PASSIVE_LISTEN);
      }
    }, 1500);
  }

  triggerPushToTalk() {
    this.setState(VOICE_STATES.RECORDING_PROMPT);
    this.playWakeChime();
    if (!this.isListening && this.recognition) {
      try { this.recognition.start(); } catch (e) {}
    }
  }

  setState(newState) {
    this.state = newState;
    if (this.onStateChange) this.onStateChange(newState);
  }

  startListening() {
    if (!this.recognition) return;
    this.setState(VOICE_STATES.PASSIVE_LISTEN);
    try {
      this.recognition.start();
    } catch (e) {}
  }

  stopListening() {
    this.setState(VOICE_STATES.IDLE);
    if (this.recognition) {
      try { this.recognition.stop(); } catch (e) {}
    }
    if (this.volumeInterval) clearInterval(this.volumeInterval);
  }

  setSpeakingState(isSpeaking, speechText = '') {
    if (isSpeaking) {
      this.currentNovaText = speechText;
      this.setState(VOICE_STATES.NOVA_SPEAKING);
    } else {
      this.currentNovaText = '';
      if (this.state === VOICE_STATES.NOVA_SPEAKING) {
        this.setState(VOICE_STATES.PASSIVE_LISTEN);
      }
    }
  }

  playWakeChime() {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(880, ctx.currentTime);
      osc.frequency.exponentialRampToValueAtTime(1760, ctx.currentTime + 0.15);
      gain.gain.setValueAtTime(0.15, ctx.currentTime);
      gain.gain.linearRampToValueAtTime(0.01, ctx.currentTime + 0.15);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start();
      osc.stop(ctx.currentTime + 0.15);
    } catch (e) {}
  }
}
