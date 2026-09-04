/**
 * NeuroGuard Offline-First Web Audio API Alarm Sound Engine
 * Provides synthesized emergency intrusion sirens with zero external network dependencies.
 * Automatically manages and unlocks AudioContext lifecycle across user gestures.
 */

class SoundEngine {
  private ctx: AudioContext | null = null;
  private sirenInterval: ReturnType<typeof setInterval> | null = null;
  private isPlaying: boolean = false;
  private highPitch: boolean = true;

  private getContext(): AudioContext | null {
    if (typeof window === 'undefined') return null;
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
      if (AudioCtx) {
        this.ctx = new AudioCtx();
      }
    }
    return this.ctx;
  }

  /**
   * Unlocks the AudioContext on user interaction to comply with browser autoplay policies.
   */
  public unlockAudio(): void {
    const ctx = this.getContext();
    if (ctx && ctx.state === 'suspended') {
      ctx.resume().then(() => {
        console.log('[NEUROGUARD AUDIO] AudioContext unlocked successfully');
      }).catch((e) => {
        console.warn('[NEUROGUARD AUDIO] AudioContext unlock error', e);
      });
    }
  }

  /**
   * Plays a brief confirmation beep (e.g. when toggling sound ON or testing audio).
   */
  public playTestBeep(): void {
    const ctx = this.getContext();
    if (!ctx) return;
    if (ctx.state === 'suspended') {
      ctx.resume().catch(() => {});
    }

    try {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();

      osc.type = 'sine';
      osc.frequency.setValueAtTime(587.33, ctx.currentTime); // D5 pitch
      gain.gain.setValueAtTime(0.15, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.15);

      osc.connect(gain);
      gain.connect(ctx.destination);

      osc.start();
      osc.stop(ctx.currentTime + 0.15);
      console.log('[NEUROGUARD AUDIO] Test beep played successfully');
    } catch (e) {
      console.warn('[NEUROGUARD AUDIO] Test beep error', e);
    }
  }

  /**
   * Starts playing the dual-pitch siren tone loop (A5 880Hz <-> D5 587Hz).
   */
  public startSiren(): void {
    if (this.isPlaying) return;
    const ctx = this.getContext();
    if (!ctx) {
      console.warn('[NEUROGUARD AUDIO] Web Audio API not supported in browser');
      return;
    }

    if (ctx.state === 'suspended') {
      ctx.resume().catch(() => {});
    }

    this.isPlaying = true;
    console.log(`[NEUROGUARD AUDIO] Alarm siren started (AudioContext state: ${ctx.state})`);

    const playPulse = () => {
      if (!this.isPlaying || !this.ctx || this.ctx.state === 'closed') return;
      try {
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();

        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(this.highPitch ? 880 : 587.33, this.ctx.currentTime);
        this.highPitch = !this.highPitch;

        gain.gain.setValueAtTime(0.2, this.ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.01, this.ctx.currentTime + 0.35);

        osc.connect(gain);
        gain.connect(this.ctx.destination);

        osc.start();
        osc.stop(this.ctx.currentTime + 0.35);
      } catch (e) {
        console.warn('[NEUROGUARD AUDIO] Siren pulse error', e);
      }
    };

    playPulse();
    this.sirenInterval = setInterval(playPulse, 400);
  }

  /**
   * Stops the siren immediately and clears active timers.
   */
  public stopSiren(): void {
    if (!this.isPlaying && !this.sirenInterval) return;
    this.isPlaying = false;
    if (this.sirenInterval) {
      clearInterval(this.sirenInterval);
      this.sirenInterval = null;
    }
    console.log('[NEUROGUARD AUDIO] Alarm siren stopped');
  }
}

export const soundEngine = new SoundEngine();
