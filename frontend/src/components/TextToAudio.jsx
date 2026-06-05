import React, { useState, useEffect } from 'react';
import { useSpeech } from 'react-text-to-speech';
import Config from '../Config'; // Import your configuration file

const TextToAudio = (data) => {
  const [availableVoices, setAvailableVoices] = useState([]);
  const [selectedVoice, setSelectedVoice] = useState(Config.speech.defaultVoiceURI);
  const [speechRate, setSpeechRate] = useState(Config.speech.defaultRate);

  useEffect(() => {
    const synth = window.speechSynthesis;

    const loadVoices = () => {
      const voices = synth.getVoices();
      setAvailableVoices(voices);
      // Set default voice if specified in Config and available
      if (Config.speech.defaultVoiceURI) {
        const defaultVoice = voices.find(voice => voice.voiceURI === Config.speech.defaultVoiceURI);
        if (defaultVoice) {
          setSelectedVoice(defaultVoice.voiceURI);
        }
      } else if (voices.length > 0) {
        setSelectedVoice(voices.voiceURI);
      }
    };

    // Some browsers may not have voices immediately available
    if (synth.onvoiceschanged !== undefined) {
      synth.onvoiceschanged = loadVoices;
    }

    loadVoices();
  }, []);

  const {
    Text,
    speechStatus,
    isInQueue,
    start,
    pause,
    stop,
  } = useSpeech({
    text: data.text || 'This is a sample text for speech synthesis.',
    autoStart: false,
    onEnd: () => console.log('Speech ended'),
    onError: (error) => console.error('Speech synthesis error:', error),
    onStart: () => console.log('Speech started'),
    onPause: () => console.log('Speech paused'),
    onResume: () => console.log('Speech resumed'),
    onQueueEnd: () => console.log('Speech queue ended'),
    onQueueStart: () => console.log('Speech queue started'),
    onVoiceChanged: (voice) => console.log('Voice changed:', voice),
    voiceURI: selectedVoice,
    rate: speechRate,
  });

  // Auto-play when new text arrives
  useEffect(() => {
    if (data.text && data.text.trim().length > 0) {
      start();
    }
  }, [data.text, start]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', rowGap: '1rem', marginTop: '1rem', padding: '10px', backgroundColor: '#f8f9fa', borderRadius: '5px' }}>
      {data.text && (
        <>
          <div style={{ display: 'flex', columnGap: '0.5rem' }}>
            {speechStatus !== 'started' ? (
              <button onClick={start} className='btn btn-info btn-sm'>🔊 Play</button>
            ) : (
              <button onClick={pause} className='btn btn-warning btn-sm'>⏸ Pause</button>
            )}
            <button onClick={stop} className='btn btn-secondary btn-sm'>⏹ Stop</button>
          </div>
          
          <div style={{ padding: '10px', backgroundColor: 'white', borderRadius: '3px', maxHeight: '100px', overflowY: 'auto' }}>
            <p style={{ margin: 0, fontSize: '14px' }}><strong>AI Response:</strong> {data.text}</p>
          </div>
          
          <div style={{ marginTop: '0.5rem' }}>
            <label style={{ fontSize: '12px' }}>
              Voice: 
              <select
                value={selectedVoice}
                onChange={(e) => setSelectedVoice(e.target.value)}
                style={{ marginLeft: '0.5rem', padding: '4px' }}
              >
                {availableVoices.map((voice, index) => (
                  <option key={index} value={voice.voiceURI}>
                    {voice.name} ({voice.lang})
                  </option>
                ))}
              </select>
            </label>
          </div>
          
          <div style={{ marginTop: '0.5rem' }}>
            <label style={{ fontSize: '12px' }}>
              Speed: 
              <input
                type="range"
                min="0.5"
                max="2"
                step="0.1"
                value={speechRate}
                onChange={(e) => setSpeechRate(parseFloat(e.target.value))}
                style={{ marginLeft: '0.5rem', width: '100px' }}
              />
              <span style={{ marginLeft: '0.5rem' }}>{speechRate.toFixed(1)}x</span>
            </label>
          </div>
        </>
      )}
    </div>
  );
};

export default TextToAudio;
