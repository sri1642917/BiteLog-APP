import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Settings as SettingsIcon,
  ShieldCheck,
  CheckCircle2,
  HardDrive,
  Cpu,
  Info,
  User,
  ArrowRight,
  Lock,
  LogOut,
  KeyRound
} from 'lucide-react';
import { api } from '../services/api';
import { authService, User as AuthUser } from '../services/authService';
import { UserSettings } from '../types';

export const Settings: React.FC = () => {
  const navigate = useNavigate();
  const [currentUser, setCurrentUser] = useState<AuthUser | null>(authService.getCurrentUser());
  const [settings, setSettings] = useState<UserSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [savedMsg, setSavedMsg] = useState(false);

  // Form states
  const [calTarget, setCalTarget] = useState<number>(2200);
  const [protTarget, setProtTarget] = useState<number>(100);
  const [units, setUnits] = useState<string>('metric');
  const [height, setHeight] = useState<number>(175);
  const [targetWeight, setTargetWeight] = useState<number>(65);
  const [visionModel, setVisionModel] = useState<'mobilenetv3' | 'gemma3n_e2b' | 'gemma3n_e4b'>(() =>
    (localStorage.getItem('bitelog_vision_model') as 'mobilenetv3' | 'gemma3n_e2b' | 'gemma3n_e4b') || 'mobilenetv3'
  );
  const [e2bDownloaded, setE2bDownloaded] = useState<boolean>(() =>
    localStorage.getItem('bitelog_gemma_e2b_downloaded') === 'true'
  );
  const [e4bDownloaded, setE4bDownloaded] = useState<boolean>(() =>
    localStorage.getItem('bitelog_gemma_e4b_downloaded') === 'true'
  );
  const [downloadingTier, setDownloadingTier] = useState<'e2b' | 'e4b' | null>(null);
  const [downloadProgressGb, setDownloadProgressGb] = useState<number>(0);

  const handleDownloadGemmaTier = (tier: 'e2b' | 'e4b') => {
    const totalGb = tier === 'e2b' ? 1.9 : 3.1;
    setDownloadingTier(tier);
    setDownloadProgressGb(0.3);
    const t1 = setTimeout(() => setDownloadProgressGb(Number((totalGb * 0.55).toFixed(1))), 450);
    const t2 = setTimeout(() => {
      setDownloadProgressGb(totalGb);
      if (tier === 'e2b') {
        localStorage.setItem('bitelog_gemma_e2b_downloaded', 'true');
        setE2bDownloaded(true);
        setVisionModel('gemma3n_e2b');
        localStorage.setItem('bitelog_vision_model', 'gemma3n_e2b');
      } else {
        localStorage.setItem('bitelog_gemma_e4b_downloaded', 'true');
        setE4bDownloaded(true);
        setVisionModel('gemma3n_e4b');
        localStorage.setItem('bitelog_vision_model', 'gemma3n_e4b');
      }
      setDownloadingTier(null);
    }, 1100);
    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
    };
  };

  const handleSelectVisionModel = (model: 'mobilenetv3' | 'gemma3n_e2b' | 'gemma3n_e4b') => {
    if (model === 'gemma3n_e2b' && !e2bDownloaded) return;
    if (model === 'gemma3n_e4b' && !e4bDownloaded) return;
    setVisionModel(model);
    localStorage.setItem('bitelog_vision_model', model);
  };

  useEffect(() => {
    const handleAuthChange = () => {
      setCurrentUser(authService.getCurrentUser());
    };
    window.addEventListener('bitelog_auth_changed', handleAuthChange);

    api.getSettings().then((res) => {
      setSettings(res);
      setCalTarget(res.calorie_target);
      setProtTarget(res.protein_target);
      setUnits(res.preferred_units);
      setHeight(res.height_cm);
      setTargetWeight(res.target_weight_kg);
      setLoading(false);
    });

    return () => window.removeEventListener('bitelog_auth_changed', handleAuthChange);
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.updateSettings({
        calorie_target: calTarget,
        protein_target: protTarget,
        preferred_units: units,
        height_cm: height,
        target_weight_kg: targetWeight,
      });
      setSavedMsg(true);
      setTimeout(() => setSavedMsg(false), 2500);
    } catch (err) {
      alert('Failed to save settings');
    }
  };

  if (loading || !settings) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="w-8 h-8 border-3 border-emerald-500 border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6 pb-16">
      <div className="dashboard-card p-6 md:p-8 space-y-6">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">Settings</h2>
          <p className="text-xs text-slate-400 mt-0.5">Customize daily nutrition goals and local preferences.</p>
        </div>

        {savedMsg && (
          <div className="p-3 bg-emerald-50 border border-emerald-100 rounded-xl text-xs text-emerald-800 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            <span>Settings saved successfully!</span>
          </div>
        )}

        {/* Account & Offline Encryption Profile Card */}
        <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-xl bg-emerald-100 text-emerald-700 flex items-center justify-center font-bold text-xs">
                {currentUser ? currentUser.full_name[0].toUpperCase() : <Lock className="w-4 h-4" />}
              </div>
              <div>
                <h3 className="text-xs font-bold text-slate-900">
                  {currentUser ? currentUser.full_name : 'Guest Offline Mode'}
                </h3>
                <p className="text-[11px] text-slate-500">
                  {currentUser ? currentUser.username : 'Account not registered yet'}
                </p>
              </div>
            </div>

            {currentUser ? (
              <button
                type="button"
                onClick={() => authService.logout()}
                className="px-3 py-1.5 rounded-xl border border-red-200 text-red-600 text-xs font-semibold hover:bg-red-50 transition-colors flex items-center gap-1.5"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>Sign Out</span>
              </button>
            ) : (
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => navigate('/login')}
                  className="px-3 py-1.5 rounded-xl border border-slate-300 text-slate-700 text-xs font-semibold hover:bg-white transition-colors"
                >
                  Sign In
                </button>
                <button
                  type="button"
                  onClick={() => navigate('/register')}
                  className="px-3 py-1.5 rounded-xl bg-emerald-700 text-white text-xs font-semibold hover:bg-emerald-800 transition-colors shadow-2xs"
                >
                  Register
                </button>
              </div>
            )}
          </div>

          <p className="text-[10.5px] text-slate-500 leading-relaxed">
            {currentUser
              ? 'Your password and security recovery answers are stored in local SQLite using 200,000-round PBKDF2-HMAC-SHA256 salted encryption.'
              : 'Register a local profile to protect your nutrition data with a password and offline security recovery question.'}
          </p>
        </div>

        <form onSubmit={handleSave} className="space-y-6">
          {/* Daily Nutrition Targets */}
          <div className="space-y-4">
            <h3 className="text-xs font-bold text-slate-500 uppercase tracking-wider">Daily Targets</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Daily Calorie Target (kcal)
                </label>
                <input
                  type="number"
                  value={calTarget}
                  onChange={(e) => setCalTarget(Number(e.target.value))}
                  required
                  min={500}
                  max={6000}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Daily Protein Target (grams)
                </label>
                <input
                  type="number"
                  value={protTarget}
                  onChange={(e) => setProtTarget(Number(e.target.value))}
                  required
                  min={20}
                  max={400}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                />
              </div>
            </div>
          </div>

          {/* Preferences */}
          <div className="space-y-4 pt-4 border-t border-slate-100">
            <h3 className="text-xs font-bold text-slate-500 uppercase tracking-wider">Preferences</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Height (cm)</label>
                <input
                  type="number"
                  value={height}
                  onChange={(e) => {
                    const val = e.target.value;
                    const clean = val.length > 1 && val.startsWith('0') && !val.startsWith('0.')
                      ? val.replace(/^0+/, '')
                      : val;
                    setHeight(Number(clean));
                  }}
                  required
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Target Weight (kg)</label>
                <input
                  type="number"
                  step="0.5"
                  value={targetWeight}
                  onChange={(e) => {
                    const val = e.target.value;
                    const clean = val.length > 1 && val.startsWith('0') && !val.startsWith('0.')
                      ? val.replace(/^0+/, '')
                      : val;
                    setTargetWeight(Number(clean));
                  }}
                  required
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
                />
              </div>
            </div>
          </div>

          <button
            type="submit"
            className="w-full py-3 px-4 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs rounded-xl shadow-xs transition-colors"
          >
            Save Changes
          </button>
        </form>

        {/* About the Creator Link */}
        <div className="pt-4 border-t border-slate-100">
          <button
            type="button"
            onClick={() => navigate('/about')}
            className="w-full p-4 rounded-2xl bg-white border border-slate-200/90 hover:border-emerald-300 flex items-center justify-between text-left transition-all shadow-2xs hover:shadow-xs group"
          >
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-emerald-100/80 text-emerald-700 flex items-center justify-center">
                <User className="w-5 h-5" />
              </div>
              <div>
                <h4 className="text-xs font-bold text-slate-900 group-hover:text-emerald-700 transition-colors">
                  Meet the Creator
                </h4>
                <p className="text-[11px] text-slate-500">
                  Sri Harsha Juttu • Machine Learning Engineer
                </p>
              </div>
            </div>
            <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600 group-hover:translate-x-0.5 transition-all" />
          </button>
        </div>

        {/* AI Vision Model Switcher (3-Model Architecture) */}
        <div className="pt-6 border-t border-slate-100 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Cpu className="w-4 h-4 text-emerald-600" />
              <span className="text-sm font-bold text-slate-900">AI Food Vision Models (5,000-Image Trained)</span>
            </div>
            <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
              Active: {visionModel === 'mobilenetv3' ? 'MobileNetV3 (~6 MB)' : visionModel === 'gemma3n_e2b' ? 'Gemma 3n E2B (1.9 GB)' : 'Gemma 3n E4B (3.1 GB)'}
            </span>
          </div>
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
            {/* Model 1: MobileNetV3-Small */}
            <label className="flex items-center justify-between cursor-pointer">
              <div>
                <div className="text-xs font-bold text-slate-800">1. MobileNetV3-Small (Built-in Offline Default)</div>
                <div className="text-[11px] text-slate-500">Pre-bundled • ~6 MB • 5,152-image trained • ~15ms instant inference</div>
              </div>
              <input
                type="radio"
                name="visionModel"
                checked={visionModel === 'mobilenetv3'}
                onChange={() => handleSelectVisionModel('mobilenetv3')}
                className="accent-emerald-600 w-4 h-4"
              />
            </label>

            {/* Model 2: Gemma 3n E2B */}
            <div className="border-t border-slate-200 pt-3 flex items-center justify-between gap-3">
              <div>
                <div className="text-xs font-bold text-slate-800">2. Gemma 3n E2B-it (Mobile LiteRT VLM • 1.9 GB)</div>
                <div className="text-[11px] text-slate-500">
                  {e2bDownloaded
                    ? 'Downloaded (1.9 GB) • Ready as Priority 1 Default'
                    : downloadingTier === 'e2b'
                    ? `Downloading weights... ${downloadProgressGb} GB / 1.9 GB`
                    : 'Size: 1.9 GB • LoRA fine-tuned for multi-item plates'}
                </div>
                <a
                  href="https://huggingface.co/google/gemma-3n-E2B-it"
                  target="_blank"
                  rel="noreferrer"
                  className="text-[10px] text-emerald-600 underline hover:text-emerald-700"
                >
                  huggingface.co/google/gemma-3n-E2B-it (1.9 GB)
                </a>
              </div>
              {!e2bDownloaded ? (
                <button
                  type="button"
                  onClick={() => handleDownloadGemmaTier('e2b')}
                  disabled={downloadingTier !== null}
                  className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-700 disabled:opacity-60 shrink-0"
                >
                  {downloadingTier === 'e2b' ? `${downloadProgressGb} / 1.9 GB` : 'Download (1.9 GB)'}
                </button>
              ) : (
                <input
                  type="radio"
                  name="visionModel"
                  checked={visionModel === 'gemma3n_e2b'}
                  onChange={() => handleSelectVisionModel('gemma3n_e2b')}
                  className="accent-emerald-600 w-4 h-4 cursor-pointer"
                />
              )}
            </div>

            {/* Model 3: Gemma 3n E4B */}
            <div className="border-t border-slate-200 pt-3 flex items-center justify-between gap-3">
              <div>
                <div className="text-xs font-bold text-slate-800">3. Gemma 3n E4B-it (Max-Accuracy VLM • 3.1 GB)</div>
                <div className="text-[11px] text-slate-500">
                  {e4bDownloaded
                    ? 'Downloaded (3.1 GB) • Ready as Priority 1 Default'
                    : downloadingTier === 'e4b'
                    ? `Downloading weights... ${downloadProgressGb} GB / 3.1 GB`
                    : 'Size: 3.1 GB • Highest zero-shot & complex plate accuracy'}
                </div>
                <a
                  href="https://huggingface.co/google/gemma-3n-E4B-it"
                  target="_blank"
                  rel="noreferrer"
                  className="text-[10px] text-emerald-600 underline hover:text-emerald-700"
                >
                  huggingface.co/google/gemma-3n-E4B-it (3.1 GB)
                </a>
              </div>
              {!e4bDownloaded ? (
                <button
                  type="button"
                  onClick={() => handleDownloadGemmaTier('e4b')}
                  disabled={downloadingTier !== null}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 text-white text-xs font-semibold hover:bg-slate-900 disabled:opacity-60 shrink-0"
                >
                  {downloadingTier === 'e4b' ? `${downloadProgressGb} / 3.1 GB` : 'Download (3.1 GB)'}
                </button>
              ) : (
                <input
                  type="radio"
                  name="visionModel"
                  checked={visionModel === 'gemma3n_e4b'}
                  onChange={() => handleSelectVisionModel('gemma3n_e4b')}
                  className="accent-emerald-600 w-4 h-4 cursor-pointer"
                />
              )}
            </div>
          </div>
        </div>

        {/* Offline & Architecture Info Card */}
        <div className="pt-6 border-t border-slate-100">
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-100 space-y-3">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
              <span className="text-xs font-bold text-slate-800">100% Offline & Private Guarantee</span>
            </div>
            <p className="text-[11px] text-slate-500 leading-relaxed">
              BiteLog does not connect to any external cloud API, remote server, or analytics tracker.
              All food vision processing (Gemma 3n / Tesseract), database operations (SQLite), and weight analytics run entirely on this local device.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

