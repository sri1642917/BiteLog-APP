import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Flame,
  Dumbbell,
  Scale,
  Calendar,
  BarChart3,
  PlusSquare,
  ArrowRight,
  Sparkles,
  UtensilsCrossed,
  Plus,
  Camera,
  Image as ImageIcon,
  X
} from 'lucide-react';
import { api } from '../services/api';
import { DashboardSummary } from '../types';
import { getLocalDateString } from '../utils/dateUtils';
import { useLanguage } from '../utils/i18n';
import { CameraCaptureModal } from '../components/CameraCaptureModal';

// Zero initial state: completely clean, no mock or random data
const ZERO_SUMMARY: DashboardSummary = {
  date: getLocalDateString(),
  today_calories: {
    total: 0,
    target: 2200,
    percentage: 0,
    remaining: 2200,
    exceeded: 0,
  },
  today_protein: {
    total: 0,
    target: 100,
    percentage: 0,
    remaining: 100,
    exceeded: 0,
  },
  weight: {
    current: 72.0,
    target: 65.0,
    progress_percentage: 35,
  },
  entries_summary: {
    count: 0,
    last_entry_time: 'None',
  },
  recent_entries: [],
};

export const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const { t } = useLanguage();
  const [summary, setSummary] = useState<DashboardSummary>(ZERO_SUMMARY);
  const [showAddChoice, setShowAddChoice] = useState(false);
  const [showLiveCamera, setShowLiveCamera] = useState(false);
  const [waterMl, setWaterMl] = useState<number>(() => {
    const k = `bitelog_water_${getLocalDateString()}`;
    return parseInt(localStorage.getItem(k) || '0', 10) || 0;
  });

  const handleAddWater = (delta: number) => {
    const next = Math.max(0, waterMl + delta);
    setWaterMl(next);
    localStorage.setItem(`bitelog_water_${getLocalDateString()}`, String(next));
  };

  const directUploadInputRef = useRef<HTMLInputElement>(null);

  const loadData = async () => {
    try {
      const todayDate = getLocalDateString();
      const sumRes = await api.getDashboardSummary(todayDate);
      if (sumRes) {
        setSummary(sumRes);
      }
    } catch (err) {
      console.warn('Backend loading in background; using clean zero state.', err);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleFileCapturedFromHome = (file: File) => {
    setShowAddChoice(false);
    setShowLiveCamera(false);
    navigate('/add-entry', { state: { capturedFile: file } });
  };

  const handleDirectUploadChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      handleFileCapturedFromHome(file);
    }
  };

  const hasEntries = summary.today_calories.total > 0 || summary.today_protein.total > 0 || summary.entries_summary.count > 0;
  const calPercent = Math.min(100, Math.round(summary.today_calories.percentage));
  const protPercent = Math.min(100, Math.round(summary.today_protein.percentage));

  // Filter only today's entries from recent entries list if present
  const todayStr = getLocalDateString();
  const todayEntries = summary.recent_entries.filter(e => e.date === todayStr || e.date === 'Today');

  return (
    <div className="space-y-4 pb-20 select-none">
      {/* Hidden synchronous file input for direct Gallery/Upload selection */}
      <input
        ref={directUploadInputRef}
        type="file"
        accept="image/png,image/jpeg,image/webp,image/jpg,image/*"
        onChange={handleDirectUploadChange}
        className="hidden"
      />

      {/* Live Camera Viewfinder Modal */}
      <CameraCaptureModal
        isOpen={showLiveCamera}
        onClose={() => setShowLiveCamera(false)}
        onCapture={handleFileCapturedFromHome}
      />

      {/* ================= REPHRASED TOP MOTIVATIONAL BANNER ================= */}
      {!hasEntries ? (
        <div className="bg-gradient-to-br from-emerald-500/10 via-emerald-500/5 to-transparent border border-emerald-500/20 rounded-2xl p-4 relative overflow-hidden">
          <div className="flex items-start gap-3">
            <div className="w-9 h-9 rounded-xl bg-emerald-500 text-white flex items-center justify-center shrink-0 shadow-sm shadow-emerald-500/20">
              <Sparkles className="w-4 h-4 fill-white/20 stroke-[2.2]" />
            </div>
            <div className="flex-1">
              <h3 className="text-xs font-bold text-slate-900 tracking-tight">
                Ready to Track Today?
              </h3>
              <p className="text-[11px] text-slate-500 mt-0.5 leading-relaxed">
                Every goal begins with your first meal. Once you add your entries, this dashboard will visualize your daily calorie & protein progress.
              </p>
              <button
                type="button"
                onClick={() => setShowAddChoice(true)}
                className="btn-tactile mt-2.5 inline-flex items-center gap-1.5 px-3.5 py-2 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-700 hover:to-teal-700 text-white text-[11px] font-bold rounded-xl shadow-sm"
              >
                <Plus className="w-3.5 h-3.5 stroke-[2.5]" />
                <span>Log Today's First Meal</span>
              </button>
            </div>
          </div>
        </div>
      ) : (
        <div className="bg-emerald-50 border border-emerald-100/80 rounded-2xl px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></div>
            <span className="text-xs font-bold text-emerald-900">
              {summary.entries_summary.count} {summary.entries_summary.count === 1 ? 'meal' : 'meals'} logged today
            </span>
          </div>
          <button
            type="button"
            onClick={() => setShowAddChoice(true)}
            className="btn-tactile text-xs font-bold text-emerald-700 hover:text-emerald-800 bg-white px-2.5 py-1 rounded-lg border border-emerald-200/80 shadow-2xs flex items-center gap-1"
          >
            <span>+ Add More</span>
          </button>
        </div>
      )}

      {/* ================= 1. TODAY'S CALORIES CARD (Clean 0 State) ================= */}
      <div className="bg-white rounded-2xl p-4 border border-slate-100 shadow-[0_2px_12px_rgba(0,0,0,0.03)]">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-orange-50 flex items-center justify-center text-orange-500">
            <Flame className="w-5 h-5 fill-orange-500/20 stroke-[2.2]" />
          </div>
          <div>
            <p className="text-xs text-slate-400 font-medium">Calories</p>
            <h3 className="text-2xl font-bold text-slate-900 tracking-tight">
              {Math.round(summary.today_calories.total).toLocaleString()}{' '}
              <span className="text-sm font-normal text-slate-500">kcal</span>
            </h3>
          </div>
        </div>

        <div className="mt-3">
          <div className="flex justify-between text-[11px] font-medium text-slate-400 mb-1.5">
            <span>{calPercent}% of {summary.today_calories.target.toLocaleString()} kcal</span>
            <span>{Math.round(summary.today_calories.remaining).toLocaleString()} kcal left</span>
          </div>
          <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-orange-400 to-orange-500 rounded-full transition-all duration-500"
              style={{ width: `${Math.min(100, calPercent)}%` }}
            ></div>
          </div>
        </div>
      </div>

      {/* ================= 2. TODAY'S PROTEIN CARD (Clean 0 State) ================= */}
      <div className="bg-white rounded-2xl p-4 border border-slate-100 shadow-[0_2px_12px_rgba(0,0,0,0.03)]">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-emerald-50 flex items-center justify-center text-emerald-500">
            <Dumbbell className="w-5 h-5 stroke-[2.2]" />
          </div>
          <div>
            <p className="text-xs text-slate-400 font-medium">Protein</p>
            <h3 className="text-2xl font-bold text-slate-900 tracking-tight">
              {Math.round(summary.today_protein.total)}{' '}
              <span className="text-sm font-normal text-slate-500">g</span>
            </h3>
          </div>
        </div>

        <div className="mt-3">
          <div className="flex justify-between text-[11px] font-medium text-slate-400 mb-1.5">
            <span>{protPercent}% of {summary.today_protein.target} g</span>
            <span>{Math.round(summary.today_protein.remaining)} g left</span>
          </div>
          <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-emerald-500 rounded-full transition-all duration-500"
              style={{ width: `${Math.min(100, protPercent)}%` }}
            ></div>
          </div>
        </div>
      </div>

      {/* ================= 2B. CARBS / FATS / FIBER + WATER INTAKE ================= */}
      <div className="grid grid-cols-3 gap-2.5">
        <div className="bg-white rounded-2xl p-3 border border-slate-100 shadow-[0_2px_10px_rgba(0,0,0,0.02)]">
          <div className="text-[10px] font-semibold text-slate-400">Carbs</div>
          <div className="text-sm font-bold text-slate-900 mt-0.5">
            {Math.round(summary.recent_entries.reduce((s, e) => s + (e.carbs_g || 0), 0))}g
          </div>
          <div className="w-full h-1.5 bg-slate-100 rounded-full mt-1.5 overflow-hidden">
            <div className="h-full bg-amber-400 rounded-full" style={{ width: `${Math.min(100, Math.round((summary.recent_entries.reduce((s, e) => s + (e.carbs_g || 0), 0) / 260) * 100))}%` }} />
          </div>
        </div>
        <div className="bg-white rounded-2xl p-3 border border-slate-100 shadow-[0_2px_10px_rgba(0,0,0,0.02)]">
          <div className="text-[10px] font-semibold text-slate-400">Fats</div>
          <div className="text-sm font-bold text-slate-900 mt-0.5">
            {Math.round(summary.recent_entries.reduce((s, e) => s + (e.fats_g || 0), 0))}g
          </div>
          <div className="w-full h-1.5 bg-slate-100 rounded-full mt-1.5 overflow-hidden">
            <div className="h-full bg-rose-400 rounded-full" style={{ width: `${Math.min(100, Math.round((summary.recent_entries.reduce((s, e) => s + (e.fats_g || 0), 0) / 70) * 100))}%` }} />
          </div>
        </div>
        <div className="bg-white rounded-2xl p-3 border border-slate-100 shadow-[0_2px_10px_rgba(0,0,0,0.02)]">
          <div className="text-[10px] font-semibold text-slate-400">Fiber</div>
          <div className="text-sm font-bold text-slate-900 mt-0.5">
            {Math.round(summary.recent_entries.reduce((s, e) => s + (e.fiber_g || 0), 0))}g
          </div>
          <div className="w-full h-1.5 bg-slate-100 rounded-full mt-1.5 overflow-hidden">
            <div className="h-full bg-teal-500 rounded-full" style={{ width: `${Math.min(100, Math.round((summary.recent_entries.reduce((s, e) => s + (e.fiber_g || 0), 0) / 30) * 100))}%` }} />
          </div>
        </div>
      </div>

      <div className="bg-white rounded-2xl p-3.5 border border-slate-100 shadow-[0_2px_12px_rgba(0,0,0,0.03)] flex items-center justify-between gap-3">
        <div>
          <div className="text-xs font-bold text-slate-800">💧 Water Intake</div>
          <div className="text-[11px] text-slate-500">{waterMl} / 2,500 ml ({Math.min(100, Math.round((waterMl / 2500) * 100))}%)</div>
        </div>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => handleAddWater(-250)}
            className="px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 text-xs font-bold hover:bg-slate-200"
          >
            -250ml
          </button>
          <button
            type="button"
            onClick={() => handleAddWater(250)}
            className="px-2.5 py-1 rounded-lg bg-sky-500 text-white text-xs font-bold hover:bg-sky-600"
          >
            +250ml
          </button>
        </div>
      </div>

      {/* ================= 3. 2X2 QUICK ACTION SHORTCUTS ================= */}
      <div className="grid grid-cols-2 gap-3 pt-1">
        {/* Add Entry */}
        <button
          type="button"
          onClick={() => setShowAddChoice(true)}
          className="card-tactile bg-white rounded-2xl p-4 flex flex-col items-center justify-center text-center gap-2.5 border border-slate-100 shadow-[0_2px_12px_rgba(0,0,0,0.03)] group"
        >
          <div className="w-11 h-11 rounded-xl bg-emerald-50/70 group-hover:bg-emerald-100/80 flex items-center justify-center text-emerald-600 border border-emerald-100 shadow-2xs transition-colors">
            <PlusSquare className="w-5 h-5 stroke-[2]" />
          </div>
          <span className="text-xs font-semibold text-slate-800">Add Entry</span>
        </button>

        {/* Calendar */}
        <Link
          to="/calendar"
          className="card-tactile bg-white rounded-2xl p-4 flex flex-col items-center justify-center text-center gap-2.5 border border-slate-100 shadow-[0_2px_12px_rgba(0,0,0,0.03)] group"
        >
          <div className="w-11 h-11 rounded-xl bg-blue-50/70 group-hover:bg-blue-100/80 flex items-center justify-center text-blue-600 border border-blue-100 shadow-2xs transition-colors">
            <Calendar className="w-5 h-5 stroke-[2]" />
          </div>
          <span className="text-xs font-semibold text-slate-800">Calendar</span>
        </Link>

        {/* Reports */}
        <Link
          to="/reports/weekly"
          className="card-tactile bg-white rounded-2xl p-4 flex flex-col items-center justify-center text-center gap-2.5 border border-slate-100 shadow-[0_2px_12px_rgba(0,0,0,0.03)] group"
        >
          <div className="w-11 h-11 rounded-xl bg-orange-50/70 group-hover:bg-orange-100/80 flex items-center justify-center text-orange-500 border border-orange-100 shadow-2xs transition-colors">
            <BarChart3 className="w-5 h-5 stroke-[2]" />
          </div>
          <span className="text-xs font-semibold text-slate-800">Reports</span>
        </Link>

        {/* Weight & Goals */}
        <Link
          to="/weight-goals"
          className="card-tactile bg-white rounded-2xl p-4 flex flex-col items-center justify-center text-center gap-2.5 border border-slate-100 shadow-[0_2px_12px_rgba(0,0,0,0.03)] group"
        >
          <div className="w-11 h-11 rounded-xl bg-purple-50/70 group-hover:bg-purple-100/80 flex items-center justify-center text-purple-600 border border-purple-100 shadow-2xs transition-colors">
            <Scale className="w-5 h-5 stroke-[2]" />
          </div>
          <span className="text-xs font-semibold text-slate-800">{t('nav_weight')}</span>
        </Link>
      </div>

      {/* ================= 4. TODAY'S ENTRIES LIST ================= */}
      <div className="bg-white rounded-2xl p-4 border border-slate-100 shadow-[0_2px_12px_rgba(0,0,0,0.03)]">
        <div className="flex items-center justify-between mb-3">
          <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider">Today's Meals</h4>
          {hasEntries && (
            <Link to="/history" className="text-xs font-semibold text-emerald-600 hover:text-emerald-700 flex items-center gap-1">
              <span>View History</span>
              <ArrowRight className="w-3 h-3" />
            </Link>
          )}
        </div>

        {todayEntries.length === 0 ? (
          <div className="py-6 px-4 text-center rounded-xl bg-slate-50/60 border border-dashed border-slate-200 flex flex-col items-center justify-center">
            <div className="w-9 h-9 rounded-full bg-slate-100 flex items-center justify-center text-slate-400 mb-2">
              <UtensilsCrossed className="w-4 h-4 stroke-[1.8]" />
            </div>
            <p className="text-xs font-semibold text-slate-700">No meals logged yet today</p>
            <p className="text-[11px] text-slate-400 mt-0.5 max-w-[220px]">
              Snap a live food photo or upload from gallery to track your daily progress.
            </p>
            <button
              type="button"
              onClick={() => setShowAddChoice(true)}
              className="btn-tactile mt-3 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-bold shadow-xs"
            >
              + Add Entry
            </button>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {todayEntries.map((entry) => (
              <div key={entry.id} className="py-2.5 flex items-center justify-between gap-2">
                <div className="space-y-0.5 min-w-0">
                  <div className="flex items-center gap-1.5 flex-wrap">
                    <span className="text-[10px] font-bold text-emerald-800 bg-emerald-50 border border-emerald-200/70 px-1.5 py-0.5 rounded-md">
                      {entry.meal_type || 'Meal'}
                    </span>
                    {entry.food_name && (
                      <span className="text-xs font-bold text-slate-800 truncate">
                        {entry.food_name}
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2 text-xs">
                    <span className="font-bold text-slate-900">
                      {entry.calories_kcal} <span className="text-[10px] font-normal text-slate-500">kcal</span>
                    </span>
                    <span className="font-bold text-emerald-600">
                      {entry.protein_g}g prot
                    </span>
                    {entry.carbs_g ? (
                      <span className="text-[10px] font-semibold text-slate-500">
                        {entry.carbs_g}g carb
                      </span>
                    ) : null}
                    {entry.fiber_g && entry.fiber_g > 0 ? (
                      <span className="text-[10px] font-semibold text-blue-600">
                        {entry.fiber_g}g fib
                      </span>
                    ) : null}
                  </div>
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  <span className="text-[10px] text-slate-400 font-medium">{entry.time}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* ================= 2-OPTION ACTION SHEET FOR ADD ENTRY ================= */}
      {showAddChoice && (
        <div
          className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-end sm:items-center justify-center p-0 sm:p-4 animate-in fade-in duration-150"
          onClick={() => setShowAddChoice(false)}
        >
          <div
            className="w-full sm:max-w-sm bg-white rounded-t-3xl sm:rounded-3xl p-5 shadow-2xl border border-slate-100 space-y-4 animate-in slide-in-from-bottom-6 duration-200"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-slate-900">Add Meal Entry</h3>
                <p className="text-[11px] text-slate-400">Choose how you'd like to capture your food</p>
              </div>
              <button
                type="button"
                onClick={() => setShowAddChoice(false)}
                className="p-1.5 text-slate-400 hover:text-slate-600 rounded-full hover:bg-slate-100 transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-2.5 pt-1">
              {/* Option 1: Open Camera (Launches Live Camera Viewfinder directly on tap!) */}
              <button
                type="button"
                onClick={() => {
                  setShowAddChoice(false);
                  setShowLiveCamera(true);
                }}
                className="btn-tactile w-full p-3.5 bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-600 hover:to-teal-700 text-white rounded-2xl flex items-center gap-3.5 shadow-md text-left"
              >
                <div className="w-10 h-10 rounded-xl bg-white/20 flex items-center justify-center shrink-0">
                  <Camera className="w-5 h-5 text-white stroke-[2.2]" />
                </div>
                <div>
                  <div className="text-xs font-bold leading-tight">1. Open Camera</div>
                  <div className="text-[10.5px] text-emerald-100 leading-tight mt-0.5">
                    Snap a live picture via device camera
                  </div>
                </div>
              </button>

              {/* Option 2: Upload Image (Synchronously opens gallery picker on tap!) */}
              <button
                type="button"
                onClick={() => {
                  if (directUploadInputRef.current) {
                    directUploadInputRef.current.value = '';
                    directUploadInputRef.current.click();
                  } else {
                    setShowAddChoice(false);
                    navigate('/add-entry');
                  }
                }}
                className="btn-tactile w-full p-3.5 bg-white hover:bg-slate-50 border border-slate-200/90 text-slate-800 rounded-2xl flex items-center gap-3.5 shadow-2xs text-left"
              >
                <div className="w-10 h-10 rounded-xl bg-slate-100 flex items-center justify-center shrink-0 text-blue-600">
                  <ImageIcon className="w-5 h-5 stroke-[2.2]" />
                </div>
                <div>
                  <div className="text-xs font-bold leading-tight">2. Upload Image</div>
                  <div className="text-[10.5px] text-slate-500 leading-tight mt-0.5">
                    Choose an existing photo from gallery or files
                  </div>
                </div>
              </button>
            </div>

            <button
              type="button"
              onClick={() => setShowAddChoice(false)}
              className="w-full py-2.5 text-center text-xs font-semibold text-slate-500 hover:text-slate-800 cursor-pointer"
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
