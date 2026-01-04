import React, { useState, useEffect, useMemo, useCallback } from 'react';
import {
  Play, // 👈 BUNU EKLE
  BarChart3, Settings, Home, Activity, CheckCircle, FileText,
  Download, Upload, Printer, Maximize2, ChevronDown, Database,
  AlertTriangle, Layers, LineChart, Shield, Zap, Scale, Target,
  Calculator, Bell, User, Menu, X, Filter, Eye, RotateCcw,
  Save, Copy, Share2, ArrowRight, ChevronRight, Cpu, HardDrive,
  Globe, Package, Search, Hash, Ruler, Weight, Box, Grid,
  ChevronLeft, ChevronUp, RefreshCw, Wrench, AlertCircle, Check
} from 'lucide-react';


import {
  LineChart as RechartsLineChart, Line,
  BarChart as RechartsBarChart, Bar,
  AreaChart as RechartsAreaChart, Area,
  XAxis, YAxis, CartesianGrid, Tooltip,
  Legend, ResponsiveContainer, Cell, PieChart, Pie, ScatterChart, Scatter
} from 'recharts';

// ============================================================================
// AWS EC2 API SERVICES
// ============================================================================
const API_BASE_URL = 'http://51.20.54.11';

class EnterpriseAPI {
  static async calculate(inputData) {
    try {
      const response = await fetch(`${API_BASE_URL}/calculate`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Client': 'Purlin-Enterprise-Pro',
          'X-Version': '3.0.0',
          'X-Request-ID': Date.now().toString()
        },
        body: JSON.stringify(inputData)
      });

      if (!response.ok) {
        throw new Error(`Backend Error ${response.status}`);
      }

      return await response.json();
    } catch (error) {
      console.error('API Calculate Error:', error);
      throw error;
    }
  }

  // Database'den profil bilgilerini çek
  static async getProfile(profileName) {
    try {
      const response = await fetch(`${API_BASE_URL}/profiles/${encodeURIComponent(profileName)}`);
      if (!response.ok) {
        throw new Error(`Profile not found: ${profileName}`);
      }
      return await response.json();
    } catch (error) {
      console.warn('Profile API Error:', error);
      return null;
    }
  }

  // Tüm profilleri listele
  static async listProfiles() {
    try {
      const response = await fetch(`${API_BASE_URL}/profiles`);
      if (!response.ok) {
        // Fallback to local database
        return EnterpriseAPI.getLocalProfiles();
      }
      return await response.json();
    } catch (error) {
      console.warn('List Profiles Error:', error);
      return EnterpriseAPI.getLocalProfiles();
    }
  }

  // Local fallback database
  static getLocalProfiles() {
    return [
      { id: 1, name: 'IPE 80', family: 'IPE', h_mm: 80, b_mm: 46, t_mm: 3.8, Iy_mm4: 801000, Iz_mm4: 84900, fy_mpa: 235 },
      { id: 2, name: 'IPE 100', family: 'IPE', h_mm: 100, b_mm: 55, t_mm: 4.1, Iy_mm4: 1710000, Iz_mm4: 159000, fy_mpa: 235 },
      { id: 3, name: 'IPE 120', family: 'IPE', h_mm: 120, b_mm: 64, t_mm: 4.4, Iy_mm4: 3180000, Iz_mm4: 277000, fy_mpa: 235 },
      { id: 4, name: 'IPE 140', family: 'IPE', h_mm: 140, b_mm: 73, t_mm: 4.7, Iy_mm4: 5410000, Iz_mm4: 449000, fy_mpa: 235 },
      { id: 5, name: 'IPE 160', family: 'IPE', h_mm: 160, b_mm: 82, t_mm: 5.0, Iy_mm4: 8690000, Iz_mm4: 683000, fy_mpa: 235 },
      { id: 6, name: 'IPE 180', family: 'IPE', h_mm: 180, b_mm: 91, t_mm: 5.3, Iy_mm4: 13170000, Iz_mm4: 1010000, fy_mpa: 235 },
      { id: 7, name: 'IPE 200', family: 'IPE', h_mm: 200, b_mm: 100, t_mm: 5.6, Iy_mm4: 19430000, Iz_mm4: 1420000, fy_mpa: 235 },
      { id: 8, name: 'C10020', family: 'C', h_mm: 100, b_mm: 43, t_mm: 2.0, Iy_mm4: 606900, Iz_mm4: 100900, fy_mpa: 235 },
      { id: 9, name: 'C15020', family: 'C', h_mm: 150, b_mm: 65, t_mm: 2.0, Iy_mm4: 2121700, Iz_mm4: 342600, fy_mpa: 235 },
      { id: 10, name: 'C20020', family: 'C', h_mm: 200, b_mm: 85, t_mm: 2.0, Iy_mm4: 4893600, Iz_mm4: 741500, fy_mpa: 235 }
    ];
  }

  // Optimize sections based on criteria
  static async optimizeSections(criteria) {
    const allProfiles = await EnterpriseAPI.listProfiles();

    return allProfiles
      .filter(profile => {
        if (criteria.families && !criteria.families.includes(profile.family)) return false;
        if (criteria.minHeight && profile.h_mm < criteria.minHeight) return false;
        if (criteria.maxHeight && profile.h_mm > criteria.maxHeight) return false;
        if (criteria.minIy && profile.Iy_mm4 < criteria.minIy) return false;
        return true;
      })
      .sort((a, b) => {
        if (criteria.sortBy === 'weight') return a.weight_kg_m - b.weight_kg_m;
        if (criteria.sortBy === 'height') return a.h_mm - b.h_mm;
        if (criteria.sortBy === 'strength') return b.Iy_mm4 - a.Iy_mm4;
        return a.name.localeCompare(b.name);
      });
  }
}

// ============================================================================
// ENGINEERING CONSTANTS & OPTIONS
// ============================================================================
const ENGINEERING_OPTIONS = {
  supportSystems: [
    { id: 'simple', label: 'Simple Span', icon: '⎺', value: ['pinned', 'roller'] },
    { id: 'continuous', label: 'Continuous Beam', icon: '⎺⎺⎺', value: ['pinned', 'roller', 'roller'] },
    { id: 'cantilever', label: 'Cantilever', icon: '⎺⎺', value: ['fixed', 'free'] }
  ],

  sagRodOptions: [
    { id: 'none', label: 'No Sag Rod', icon: <X size={16} /> },
    { id: 'center', label: 'Center Sag Rod', icon: <Hash size={16} /> },
    { id: 'third', label: 'Third Points', icon: <Grid size={16} /> }
  ],

  sheetingOptions: [
    { id: 'unbraced', label: 'Unbraced', icon: <AlertCircle size={16} /> },
    { id: 'braced', label: 'Braced (Sheeting)', icon: <Check size={16} /> }
  ],

  materials: [
    { id: 'S235', label: 'S235', fy: 235, E: 210000, color: '#3b82f6' },
    { id: 'S275', label: 'S275', fy: 275, E: 210000, color: '#10b981' },
    { id: 'S355', label: 'S355', fy: 355, E: 210000, color: '#f59e0b' },
    { id: 'A36', label: 'A36', fy: 250, E: 200000, color: '#8b5cf6' },
    { id: 'A992', label: 'A992', fy: 345, E: 200000, color: '#ef4444' }
  ],

  loadTypes: [
    { id: 'dead', label: 'Dead Load', color: '#6b7280', factor: 1.35 },
    { id: 'live', label: 'Live Load', color: '#3b82f6', factor: 1.5 },
    { id: 'snow', label: 'Snow Load', color: '#dbeafe', factor: 1.5 },
    { id: 'wind', label: 'Wind Load', color: '#93c5fd', factor: 1.5 }
  ]
};

// ============================================================================
// INITIAL STATE
// ============================================================================
const INITIAL_STATE = {
  project: {
    id: 'PUR-' + Date.now().toString().slice(-6),
    name: 'Warehouse Roof Purlin',
    engineer: 'John Smith',
    date: new Date().toISOString().split('T')[0],
    status: 'draft'
  },

  geometry: {
    span: 6.0,
    spacing: 0.35,
    slope: 10.0,
    numSpans: 1,
    supportSystem: 'simple'
  },

  section: {
    name: 'IPE 200',
    family: 'IPE',
    h_mm: 200,
    b_mm: 100,
    t_mm: 5.6,
    Iy_mm4: 19430000,
    Iz_mm4: 1420000,
    fy_mpa: 235,
    weight_kg_m: 22.4
  },

  material: {
    grade: 'S235',
    fy_mpa: 235,
    E: 210000
  },

  loads: [
    { type: 'dead', value: 0.15, name: 'Dead Load' },
    { type: 'snow', value: 0.75, name: 'Snow Load' },
    { type: 'wind', value: 0.80, name: 'Wind Pressure' }
  ],

  stability: {
    sagRod: 'center',
    sheeting: 'braced',
    fastenerSpacing: 300
  },

  analysis: {
    standard: 'EC3',
    loadCombination: 'ULS',
    includeImperfections: true
  }
};

// ============================================================================
// COMPONENTS - Enterprise Grade
// ============================================================================

const Card = ({ children, className = '', title, icon: Icon, action }) => (
  <div className={`bg-white border border-gray-200 rounded-lg shadow-sm ${className}`}>
    {(title || Icon) && (
      <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
        <div className="flex items-center gap-3">
          {Icon && <Icon className="w-5 h-5 text-gray-500" />}
          <h3 className="font-semibold text-gray-900">{title}</h3>
        </div>
        {action && <div>{action}</div>}
      </div>
    )}
    <div className="p-6">{children}</div>
  </div>
);

const MetricCard = ({ title, value, unit, trend, status, icon: Icon }) => {
  const statusColors = {
    good: 'text-green-600',
    warning: 'text-yellow-600',
    critical: 'text-red-600',
    neutral: 'text-gray-600'
  };

  return (
    <Card>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-gray-500 mb-1">{title}</p>
          <div className="flex items-baseline">
            <span className="text-2xl font-bold text-gray-900">{value}</span>
            {unit && <span className="ml-1 text-sm text-gray-500">{unit}</span>}
          </div>
          {trend && (
            <div className={`mt-2 inline-flex items-center text-xs ${trend.direction === 'up' ? 'text-green-600' : 'text-red-600'}`}>
              {trend.direction === 'up' ? '↗' : '↘'} {trend.value}%
            </div>
          )}
        </div>
        {Icon && (
          <div className={`p-2 rounded-lg ${statusColors[status] || 'text-blue-600'} bg-opacity-10 ${statusColors[status]?.replace('text', 'bg') || 'bg-blue-100'}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
    </Card>
  );
};

const SectionCard = ({ section, selected, onSelect }) => {
  const isIPE = section.family === 'IPE';
  const isC = section.family === 'C';

  return (
    <div
      className={`border rounded-lg p-4 cursor-pointer transition-all hover:shadow-md ${selected ? 'border-blue-500 bg-blue-50' : 'border-gray-200 hover:border-gray-300'}`}
      onClick={() => onSelect(section)}
    >
      <div className="flex items-start justify-between mb-3">
        <div>
          <h4 className="font-bold text-gray-900">{section.name}</h4>
          <span className="inline-block px-2 py-1 text-xs font-medium bg-gray-100 text-gray-600 rounded">
            {section.family}
          </span>
        </div>
        {selected && <Check className="w-5 h-5 text-blue-500" />}
      </div>

      <div className="grid grid-cols-2 gap-2 text-sm">
        <div className="text-gray-600">
          <div className="flex items-center gap-1">
            <Ruler className="w-3 h-3" />
            <span>Height:</span>
          </div>
          <span className="font-semibold text-gray-900">{section.h_mm} mm</span>
        </div>

        <div className="text-gray-600">
          <div className="flex items-center gap-1">
            <Weight className="w-3 h-3" />
            <span>Weight:</span>
          </div>
          <span className="font-semibold text-gray-900">{section.weight_kg_m || 'N/A'} kg/m</span>
        </div>

        <div className="text-gray-600">
          <span>Iy:</span>
          <span className="block font-semibold text-gray-900">
            {(section.Iy_mm4 / 1e6).toFixed(1)}×10⁶ mm⁴
          </span>
        </div>

        <div className="text-gray-600">
          <span>Iz:</span>
          <span className="block font-semibold text-gray-900">
            {(section.Iz_mm4 / 1e6).toFixed(2)}×10⁶ mm⁴
          </span>
        </div>
      </div>
    </div>
  );
};

const EngineeringInput = ({ label, value, onChange, unit, min, max, step = 0.1, type = 'number', disabled = false }) => (
  <div>
    <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
    <div className="relative">
      <input
        type={type}
        value={value}
        onChange={onChange}
        min={min}
        max={max}
        step={step}
        disabled={disabled}
        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:bg-gray-100 disabled:text-gray-500"
      />
      {unit && (
        <div className="absolute right-3 top-1/2 transform -translate-y-1/2 text-sm text-gray-500">
          {unit}
        </div>
      )}
    </div>
  </div>
);

const Button = ({ children, variant = 'primary', size = 'md', icon: Icon, onClick, disabled = false, fullWidth = false, className = '' }) => {
  const variants = {
    primary: 'bg-blue-600 text-white hover:bg-blue-700 focus:ring-blue-500',
    secondary: 'bg-gray-200 text-gray-900 hover:bg-gray-300 focus:ring-gray-500',
    success: 'bg-green-600 text-white hover:bg-green-700 focus:ring-green-500',
    danger: 'bg-red-600 text-white hover:bg-red-700 focus:ring-red-500',
    outline: 'bg-white border border-gray-300 text-gray-700 hover:bg-gray-50 focus:ring-gray-500'
  };

  const sizes = {
    sm: 'px-3 py-1.5 text-sm',
    md: 'px-4 py-2 text-sm',
    lg: 'px-6 py-3 text-base'
  };

  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className={`
        inline-flex items-center justify-center font-medium rounded-lg
        focus:outline-none focus:ring-2 focus:ring-offset-2
        transition-colors duration-200
        ${variants[variant]}
        ${sizes[size]}
        ${fullWidth ? 'w-full' : ''}
        ${disabled ? 'opacity-50 cursor-not-allowed' : ''}
        ${className}
      `}
    >
      {Icon && <Icon className="w-4 h-4 mr-2" />}
      {children}
    </button>
  );
};

// ============================================================================
// MAIN APP COMPONENT
// ============================================================================

const PurlinEnterprisePro = () => {
  const [state, setState] = useState(INITIAL_STATE);
  const [results, setResults] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [error, setError] = useState(null);
  const [profiles, setProfiles] = useState([]);
  const [loadingProfiles, setLoadingProfiles] = useState(true);
  const [activeTab, setActiveTab] = useState('input');
  const [optimizationResults, setOptimizationResults] = useState([]);

  // Load profiles from database on mount
  useEffect(() => {
    const loadProfiles = async () => {
      try {
        setLoadingProfiles(true);
        const data = await EnterpriseAPI.listProfiles();
        setProfiles(data);
      } catch (error) {
        console.error('Failed to load profiles:', error);
      } finally {
        setLoadingProfiles(false);
      }
    };

    loadProfiles();
  }, []);

  const handleAnalyze = async () => {
    setIsAnalyzing(true);
    setError(null);

    try {
      // Convert state to API format
      const apiInput = {
        geometry: {
          spans: [state.geometry.span],
          supports: ENGINEERING_OPTIONS.supportSystems.find(s => s.id === state.geometry.supportSystem)?.value || ['pinned', 'roller'],
          roof_angle: state.geometry.slope
        },
        section: state.section,
        loads: [
          {
            name: 'ULS_01',
            type: 'ULS',
            q_gravity_kn_m: -state.loads.reduce((sum, load) => sum + load.value, 0),
            q_wind_kn_m: 0.0
          }
        ]
      };

      const data = await EnterpriseAPI.calculate(apiInput);
      setResults(data);
      setActiveTab('results');
    } catch (error) {
      setError(error.message);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleSectionSelect = async (section) => {
    // Try to get full profile data from database
    const profileData = await EnterpriseAPI.getProfile(section.name);

    if (profileData) {
      setState(prev => ({
        ...prev,
        section: {
          ...prev.section,
          ...profileData
        }
      }));
    } else {
      setState(prev => ({
        ...prev,
        section: {
          ...prev.section,
          ...section
        }
      }));
    }
  };

  const handleOptimize = async () => {
    try {
      const criteria = {
        families: ['IPE', 'C'],
        minIy: 5000000,
        sortBy: 'weight'
      };

      const optimized = await EnterpriseAPI.optimizeSections(criteria);
      setOptimizationResults(optimized);
      setActiveTab('optimization');
    } catch (error) {
      console.error('Optimization failed:', error);
    }
  };

  const updateState = (path, value) => {
    setState(prev => {
      const keys = path.split('.');
      const newState = JSON.parse(JSON.stringify(prev));
      let target = newState;

      for (let i = 0; i < keys.length - 1; i++) {
        target = target[keys[i]];
      }

      target[keys[keys.length - 1]] = value;
      return newState;
    });
  };

  // Chart data preparation
  const chartData = useMemo(() => {
    if (!results?.detailed) return { moment: [], shear: [], deflection: [] };

    const caseData = Object.values(results.detailed)[0];
    const majorData = caseData?.major;

    if (!majorData?.x) return { moment: [], shear: [], deflection: [] };

    return {
      moment: majorData.x.map((x, i) => ({
        x: Number(x).toFixed(2),
        M: Math.abs(Number(majorData.M[i])).toFixed(3)
      })),
      shear: majorData.x.map((x, i) => ({
        x: Number(x).toFixed(2),
        V: Number(majorData.V[i]).toFixed(3)
      })),
      deflection: majorData.x.map((x, i) => ({
        x: Number(x).toFixed(2),
        w: (Number(majorData.w[i]) * 1000).toFixed(2)
      }))
    };
  }, [results]);

  // Dashboard metrics
  const dashboardMetrics = useMemo(() => {
    if (!results) return [];

    const uls = results.design?.uls;
    const summary = results.summary?.[uls?.governing_case || 'ULS_01'];

    return [
      {
        title: 'Utilization',
        value: (uls?.max_utilization * 100).toFixed(1) + '%',
        unit: '',
        icon: Target,
        status: uls?.max_utilization > 0.9 ? 'critical' : uls?.max_utilization > 0.7 ? 'warning' : 'good'
      },
      {
        title: 'Major Moment',
        value: summary?.M_max_major_kNm?.toFixed(2) || '0.00',
        unit: 'kN·m',
        icon: BarChart3,
        status: 'neutral'
      },
      {
        title: 'Deflection',
        value: (summary?.d_max_major_m * 1000).toFixed(2) || '0.00',
        unit: 'mm',
        icon: Activity,
        status: 'neutral'
      },
      {
        title: 'LTB Ratio',
        value: uls?.ltb?.lambda_LT?.toFixed(3) || 'N/A',
        unit: 'λ',
        icon: Shield,
        status: 'neutral'
      }
    ];
  }, [results]);

  // Render sections based on active tab
  const renderContent = () => {
    switch (activeTab) {
      case 'input':
        return <InputPanel state={state} updateState={updateState} profiles={profiles} onSectionSelect={handleSectionSelect} loadingProfiles={loadingProfiles} />;
      case 'results':
        return <ResultsPanel results={results} chartData={chartData} metrics={dashboardMetrics} />;
      case 'optimization':
        return <OptimizationPanel results={optimizationResults} onSelect={handleSectionSelect} />;
      case 'database':
        return <DatabasePanel profiles={profiles} />;
      default:
        return <InputPanel state={state} updateState={updateState} profiles={profiles} onSectionSelect={handleSectionSelect} loadingProfiles={loadingProfiles} />;
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-blue-600 rounded-lg">
                  <Calculator className="w-6 h-6 text-white" />
                </div>
                <div>
                  <h1 className="text-xl font-bold text-gray-900">Purlin Enterprise Pro</h1>
                  <p className="text-sm text-gray-500">AWS EC2 • SQLite Database • EN 1993-1-1</p>
                </div>
              </div>

              <div className="flex items-center gap-2 ml-6">
                <span className="px-3 py-1 bg-green-100 text-green-800 text-xs font-medium rounded-full">
                  Online
                </span>
                <span className="text-xs text-gray-500">
                  Backend: {API_BASE_URL}
                </span>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <Button
                icon={Database}
                variant="outline"
                onClick={() => setActiveTab('database')}
              >
                Database
              </Button>
              <Button
                icon={Zap}
                variant="outline"
                onClick={handleOptimize}
              >
                Optimize
              </Button>
              <Button
                icon={RotateCcw}
                variant="outline"
                onClick={() => setResults(null)}
              >
                Reset
              </Button>
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="border-b border-gray-200">
          <div className="px-6 flex gap-1">
            {[
              { id: 'input', label: 'Input Parameters', icon: Settings },
              { id: 'results', label: 'Analysis Results', icon: BarChart3 },
              { id: 'optimization', label: 'Optimization', icon: Zap },
              { id: 'database', label: 'Section Database', icon: Database }
            ].map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 px-5 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === tab.id
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
                }`}
              >
                <tab.icon className="w-4 h-4" />
                {tab.label}
              </button>
            ))}
          </div>
        </nav>
      </header>

      {/* Main Content */}
      <main className="px-6 py-8">
        {error && (
          <div className="mb-6 bg-red-50 border border-red-200 rounded-lg p-4 flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
            <div>
              <p className="font-medium text-red-800">Analysis Error</p>
              <p className="text-sm text-red-600 mt-1">{error}</p>
            </div>
            <button onClick={() => setError(null)} className="ml-auto">
              <X className="w-4 h-4 text-red-500" />
            </button>
          </div>
        )}

        {/* Analysis Button */}
        {activeTab === 'input' && (
          <div className="mb-6">
            <Button
              icon={Play}
              variant="primary"
              size="lg"
              onClick={handleAnalyze}
              disabled={isAnalyzing}
              fullWidth
            >
              {isAnalyzing ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mr-2"></div>
                  Analyzing on AWS EC2...
                </>
              ) : (
                <>
                  <Play className="w-5 h-5 mr-2" />
                  Run Finite Element Analysis
                </>
              )}
            </Button>
          </div>
        )}

        {/* Content Area */}
        <div className="bg-white border border-gray-200 rounded-lg shadow-sm">
          {renderContent()}
        </div>

        {/* Footer Status */}
        <div className="mt-6 text-center text-sm text-gray-500">
          <p>Connected to AWS EC2 instance at {API_BASE_URL}</p>
          <p className="mt-1">SQLite Database: {profiles.length} steel profiles loaded</p>
        </div>
      </main>
    </div>
  );
};

// ============================================================================
// PANEL COMPONENTS
// ============================================================================

const InputPanel = ({ state, updateState, profiles, onSectionSelect, loadingProfiles }) => {
  const families = ['IPE', 'C', 'HEA'];
  const [selectedFamily, setSelectedFamily] = useState('IPE');

  const filteredProfiles = profiles.filter(p => p.family === selectedFamily);

  return (
    <div className="p-6">
      <div className="grid grid-cols-3 gap-6">
        {/* Left Column - Geometry & Loads */}
        <div className="space-y-6">
          <Card title="Geometry" icon={Ruler}>
            <div className="space-y-4">
              <EngineeringInput
                label="Span Length"
                value={state.geometry.span}
                onChange={(e) => updateState('geometry.span', parseFloat(e.target.value))}
                unit="m"
                min={1}
                max={20}
                step={0.1}
              />

              <EngineeringInput
                label="Purlin Spacing"
                value={state.geometry.spacing}
                onChange={(e) => updateState('geometry.spacing', parseFloat(e.target.value))}
                unit="m"
                min={0.1}
                max={5}
                step={0.05}
              />

              <EngineeringInput
                label="Roof Slope"
                value={state.geometry.slope}
                onChange={(e) => updateState('geometry.slope', parseFloat(e.target.value))}
                unit="°"
                min={0}
                max={90}
                step={1}
              />

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Support System</label>
                <div className="grid grid-cols-3 gap-2">
                  {ENGINEERING_OPTIONS.supportSystems.map(sys => (
                    <button
                      key={sys.id}
                      onClick={() => updateState('geometry.supportSystem', sys.id)}
                      className={`px-3 py-2 text-sm font-medium rounded border ${
                        state.geometry.supportSystem === sys.id
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-300 text-gray-700 hover:bg-gray-50'
                      }`}
                    >
                      {sys.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </Card>

          <Card title="Loads" icon={Weight}>
            <div className="space-y-3">
              {state.loads.map((load, index) => (
                <EngineeringInput
                  key={load.type}
                  label={load.name}
                  value={load.value}
                  onChange={(e) => {
                    const newLoads = [...state.loads];
                    newLoads[index].value = parseFloat(e.target.value);
                    updateState('loads', newLoads);
                  }}
                  unit="kN/m²"
                  min={0}
                  max={10}
                  step={0.05}
                />
              ))}
            </div>
          </Card>
        </div>

        {/* Middle Column - Section Selection */}
        <div className="space-y-6">
          <Card title="Section Selection" icon={Package}>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-2">Profile Family</label>
              <div className="flex gap-2">
                {families.map(family => (
                  <button
                    key={family}
                    onClick={() => setSelectedFamily(family)}
                    className={`px-4 py-2 text-sm font-medium rounded ${
                      selectedFamily === family
                        ? 'bg-blue-600 text-white'
                        : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                    }`}
                  >
                    {family}
                  </button>
                ))}
              </div>
            </div>

            {loadingProfiles ? (
              <div className="text-center py-8">
                <div className="inline-block w-8 h-8 border-2 border-gray-300 border-t-blue-600 rounded-full animate-spin"></div>
                <p className="mt-2 text-sm text-gray-500">Loading from database...</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-3 max-h-96 overflow-y-auto p-1">
                {filteredProfiles.map(profile => (
                  <SectionCard
                    key={profile.id || profile.name}
                    section={profile}
                    selected={state.section.name === profile.name}
                    onSelect={onSectionSelect}
                  />
                ))}
              </div>
            )}
          </Card>

          <Card title="Stability" icon={Shield}>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Sag Rod</label>
                <div className="grid grid-cols-3 gap-2">
                  {ENGINEERING_OPTIONS.sagRodOptions.map(opt => (
                    <button
                      key={opt.id}
                      onClick={() => updateState('stability.sagRod', opt.id)}
                      className={`px-3 py-2 text-sm font-medium rounded border flex items-center justify-center gap-2 ${
                        state.stability.sagRod === opt.id
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-300 text-gray-700 hover:bg-gray-50'
                      }`}
                    >
                      {opt.icon}
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Sheeting / Bracing</label>
                <div className="grid grid-cols-2 gap-2">
                  {ENGINEERING_OPTIONS.sheetingOptions.map(opt => (
                    <button
                      key={opt.id}
                      onClick={() => updateState('stability.sheeting', opt.id)}
                      className={`px-3 py-2 text-sm font-medium rounded border flex items-center justify-center gap-2 ${
                        state.stability.sheeting === opt.id
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-300 text-gray-700 hover:bg-gray-50'
                      }`}
                    >
                      {opt.icon}
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </Card>
        </div>

        {/* Right Column - Current Section & Material */}
        <div className="space-y-6">
          <Card title="Current Section" icon={Box}>
            <div className="space-y-4">
              <div className="bg-gray-50 rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <h4 className="font-bold text-gray-900">{state.section.name}</h4>
                  <span className="px-2 py-1 text-xs font-medium bg-gray-200 text-gray-700 rounded">
                    {state.section.family}
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-gray-600">Height (h)</p>
                    <p className="font-semibold text-gray-900">{state.section.h_mm} mm</p>
                  </div>
                  <div>
                    <p className="text-gray-600">Width (b)</p>
                    <p className="font-semibold text-gray-900">{state.section.b_mm} mm</p>
                  </div>
                  <div>
                    <p className="text-gray-600">Moment of Inertia (Iy)</p>
                    <p className="font-semibold text-gray-900">
                      {(state.section.Iy_mm4 / 1e6).toFixed(1)}×10⁶ mm⁴
                    </p>
                  </div>
                  <div>
                    <p className="text-gray-600">Moment of Inertia (Iz)</p>
                    <p className="font-semibold text-gray-900">
                      {(state.section.Iz_mm4 / 1e6).toFixed(2)}×10⁶ mm⁴
                    </p>
                  </div>
                </div>
              </div>

              {/* Simple Section Visualization */}
              <div className="relative h-32 bg-gray-100 rounded border border-gray-300 flex items-center justify-center">
                <div className="w-32 h-20 border-4 border-gray-400 relative">
                  {/* Flanges */}
                  <div className="absolute -top-1 left-0 right-0 h-3 bg-gray-600"></div>
                  <div className="absolute -bottom-1 left-0 right-0 h-3 bg-gray-600"></div>
                  {/* Web */}
                  <div className="absolute left-1/2 transform -translate-x-1/2 top-0 bottom-0 w-2 bg-gray-500"></div>
                </div>
              </div>
            </div>
          </Card>

          <Card title="Material Properties" icon={Scale}>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Steel Grade</label>
              <select
                value={state.material.grade}
                onChange={(e) => {
                  const material = ENGINEERING_OPTIONS.materials.find(m => m.id === e.target.value);
                  updateState('material.grade', e.target.value);
                  updateState('material.fy_mpa', material.fy);
                  updateState('material.E', material.E);
                  updateState('section.fy_mpa', material.fy);
                }}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                {ENGINEERING_OPTIONS.materials.map(mat => (
                  <option key={mat.id} value={mat.id}>
                    {mat.label} (fy = {mat.fy} MPa)
                  </option>
                ))}
              </select>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
              <div className="bg-gray-50 rounded p-3">
                <p className="text-gray-600">Yield Strength</p>
                <p className="font-semibold text-gray-900">{state.material.fy_mpa} MPa</p>
              </div>
              <div className="bg-gray-50 rounded p-3">
                <p className="text-gray-600">Elastic Modulus</p>
                <p className="font-semibold text-gray-900">{state.material.E} MPa</p>
              </div>
            </div>
          </Card>

          <Card title="Design Standard" icon={FileText}>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-gray-700">Standard</span>
                <span className="font-semibold text-gray-900">EN 1993-1-1</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-gray-700">Load Combination</span>
                <span className="font-semibold text-gray-900">ULS (EN 1990)</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-gray-700">Partial Factors</span>
                <span className="font-semibold text-gray-900">γ_M0 = 1.0</span>
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};

const ResultsPanel = ({ results, chartData, metrics }) => {
  if (!results) {
    return (
      <div className="p-12 text-center">
        <BarChart3 className="w-12 h-12 text-gray-400 mx-auto mb-4" />
        <h3 className="text-lg font-semibold text-gray-700 mb-2">No Analysis Results</h3>
        <p className="text-gray-500">Run analysis to view results</p>
      </div>
    );
  }

  const uls = results.design?.uls;
  const sls = results.design?.sls;
  const summary = results.summary?.[uls?.governing_case || 'ULS_01'];

  return (
    <div className="p-6">
      {/* Summary Metrics */}
      <div className="grid grid-cols-4 gap-4 mb-8">
        {metrics.map((metric, index) => (
          <MetricCard key={index} {...metric} />
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-2 gap-6 mb-8">
        <Card title="Bending Moment Diagram">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <RechartsLineChart data={chartData.moment}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis
                  dataKey="x"
                  stroke="#6b7280"
                  label={{ value: 'Position (m)', position: 'insideBottom', offset: -5 }}
                />
                <YAxis
                  stroke="#6b7280"
                  label={{ value: 'Moment (kN·m)', angle: -90, position: 'insideLeft' }}
                />
                <Tooltip />
                <Line type="monotone" dataKey="M" stroke="#3b82f6" strokeWidth={2} dot={false} />
              </RechartsLineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Deflection Diagram">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <RechartsLineChart data={chartData.deflection}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis
                  dataKey="x"
                  stroke="#6b7280"
                  label={{ value: 'Position (m)', position: 'insideBottom', offset: -5 }}
                />
                <YAxis
                  stroke="#6b7280"
                  label={{ value: 'Deflection (mm)', angle: -90, position: 'insideLeft' }}
                />
                <Tooltip />
                <Line type="monotone" dataKey="w" stroke="#10b981" strokeWidth={2} dot={false} />
              </RechartsLineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Design Checks */}
      <div className="grid grid-cols-2 gap-6">
        <Card title="Ultimate Limit State (ULS)">
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-sm text-gray-600">Design Moment</p>
                <p className="text-lg font-bold text-gray-900">{uls?.M_Ed?.toFixed(2)} kN·m</p>
              </div>
              <div>
                <p className="text-sm text-gray-600">Resistance Moment</p>
                <p className="text-lg font-bold text-gray-900">{uls?.Mb_Rd_kNm?.toFixed(2)} kN·m</p>
              </div>
            </div>

            <div>
              <p className="text-sm text-gray-600">Utilization</p>
              <div className="mt-2">
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div
                    className={`h-full rounded-full ${
                      uls?.max_utilization > 0.9 ? 'bg-red-500' :
                      uls?.max_utilization > 0.7 ? 'bg-yellow-500' : 'bg-green-500'
                    }`}
                    style={{ width: `${Math.min(uls?.max_utilization * 100, 100)}%` }}
                  />
                </div>
                <div className="flex justify-between text-sm mt-1">
                  <span>0%</span>
                  <span className="font-semibold">{(uls?.max_utilization * 100).toFixed(1)}%</span>
                  <span>100%</span>
                </div>
              </div>
            </div>

            {uls?.ltb && (
              <div className="border-t pt-4">
                <p className="text-sm font-medium text-gray-700 mb-2">Lateral Torsional Buckling</p>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="text-gray-600">M_cr</span>
                    <p className="font-semibold">{uls.ltb.M_cr_kNm?.toFixed(2)} kN·m</p>
                  </div>
                  <div>
                    <span className="text-gray-600">λ_LT</span>
                    <p className="font-semibold">{uls.ltb.lambda_LT?.toFixed(3)}</p>
                  </div>
                </div>
              </div>
            )}
          </div>
        </Card>

        <Card title="Serviceability Limit State (SLS)">
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-sm text-gray-600">Actual Deflection</p>
                <p className="text-lg font-bold text-gray-900">{sls?.actual_deflection?.toFixed(2)} mm</p>
              </div>
              <div>
                <p className="text-sm text-gray-600">Limit Deflection</p>
                <p className="text-lg font-bold text-gray-900">{sls?.limit_deflection?.toFixed(2)} mm</p>
              </div>
            </div>

            <div>
              <p className="text-sm text-gray-600">Deflection Ratio (L/{sls?.limit_ratio})</p>
              <div className="mt-2">
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div
                    className={`h-full rounded-full ${
                      sls?.deflection_ratio > 0.9 ? 'bg-red-500' :
                      sls?.deflection_ratio > 0.7 ? 'bg-yellow-500' : 'bg-green-500'
                    }`}
                    style={{ width: `${Math.min(sls?.deflection_ratio * 100, 100)}%` }}
                  />
                </div>
                <div className="flex justify-between text-sm mt-1">
                  <span>0%</span>
                  <span className="font-semibold">{(sls?.deflection_ratio * 100).toFixed(1)}%</span>
                  <span>100%</span>
                </div>
              </div>
            </div>

            <div className={`p-4 rounded-lg ${uls?.status === 'OK' && sls?.status === 'OK' ? 'bg-green-50 border border-green-200' : 'bg-red-50 border border-red-200'}`}>
              <div className="flex items-center gap-3">
                {uls?.status === 'OK' && sls?.status === 'OK' ? (
                  <>
                    <CheckCircle className="w-6 h-6 text-green-600" />
                    <div>
                      <p className="font-semibold text-green-900">Design PASSES</p>
                      <p className="text-sm text-green-700">All checks satisfied</p>
                    </div>
                  </>
                ) : (
                  <>
                    <AlertCircle className="w-6 h-6 text-red-600" />
                    <div>
                      <p className="font-semibold text-red-900">Design FAILS</p>
                      <p className="text-sm text-red-700">Some checks not satisfied</p>
                    </div>
                  </>
                )}
              </div>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
};

const OptimizationPanel = ({ results, onSelect }) => {
  if (!results || results.length === 0) {
    return (
      <div className="p-12 text-center">
        <Search className="w-12 h-12 text-gray-400 mx-auto mb-4" />
        <h3 className="text-lg font-semibold text-gray-700 mb-2">No Optimization Results</h3>
        <p className="text-gray-500">Run optimization to see recommended sections</p>
      </div>
    );
  }

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">Optimized Section Suggestions</h2>
          <p className="text-sm text-gray-500">{results.length} sections analyzed</p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-sm text-gray-600">Sorted by:</span>
          <select className="px-3 py-1 border border-gray-300 rounded text-sm">
            <option>Weight (kg/m)</option>
            <option>Height (mm)</option>
            <option>Strength (Iy)</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4">
        {results.slice(0, 6).map((section, index) => (
          <div key={section.id || section.name} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
            <div className="flex items-start justify-between mb-3">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <h4 className="font-bold text-gray-900">{section.name}</h4>
                  {index === 0 && (
                    <span className="px-2 py-0.5 bg-green-100 text-green-800 text-xs font-medium rounded">
                      Best
                    </span>
                  )}
                </div>
                <span className="inline-block px-2 py-0.5 text-xs font-medium bg-gray-100 text-gray-600 rounded">
                  {section.family}
                </span>
              </div>
              <span className="text-xs font-medium text-gray-500">#{index + 1}</span>
            </div>

            <div className="space-y-2 text-sm mb-4">
              <div className="flex justify-between">
                <span className="text-gray-600">Height:</span>
                <span className="font-semibold">{section.h_mm} mm</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Weight:</span>
                <span className="font-semibold">{section.weight_kg_m || 'N/A'} kg/m</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Iy:</span>
                <span className="font-semibold">{(section.Iy_mm4 / 1e6).toFixed(1)}×10⁶</span>
              </div>
            </div>

            <Button
              variant="outline"
              size="sm"
              fullWidth
              onClick={() => onSelect(section)}
            >
              Select Section
            </Button>
          </div>
        ))}
      </div>

      {results.length > 6 && (
        <div className="mt-6 text-center">
          <Button variant="outline" icon={ChevronDown}>
            Show {results.length - 6} More Sections
          </Button>
        </div>
      )}
    </div>
  );
};

const DatabasePanel = ({ profiles }) => {
  const [search, setSearch] = useState('');
  const [selectedFamily, setSelectedFamily] = useState('All');

  const families = ['All', ...Array.from(new Set(profiles.map(p => p.family)))];

  const filteredProfiles = profiles.filter(profile => {
    const matchesSearch = profile.name.toLowerCase().includes(search.toLowerCase()) ||
                         profile.family.toLowerCase().includes(search.toLowerCase());
    const matchesFamily = selectedFamily === 'All' || profile.family === selectedFamily;
    return matchesSearch && matchesFamily;
  });

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">Steel Profile Database</h2>
          <p className="text-sm text-gray-500">Connected to AWS EC2 SQLite Database</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="text"
              placeholder="Search profiles..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-sm w-64 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
          </div>
        </div>
      </div>

      {/* Family Filter */}
      <div className="flex gap-2 mb-6">
        {families.map(family => (
          <button
            key={family}
            onClick={() => setSelectedFamily(family)}
            className={`px-4 py-2 text-sm font-medium rounded ${
              selectedFamily === family
                ? 'bg-blue-600 text-white'
                : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
            }`}
          >
            {family}
          </button>
        ))}
      </div>

      {/* Database Table */}
      <div className="overflow-x-auto border border-gray-200 rounded-lg">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Profile
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Family
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Dimensions (mm)
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Iy (mm⁴)
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Iz (mm⁴)
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Material
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {filteredProfiles.map((profile, index) => (
              <tr key={profile.id || profile.name} className={index % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                <td className="px-6 py-4 whitespace-nowrap">
                  <div className="font-medium text-gray-900">{profile.name}</div>
                </td>
                <td className="px-6 py-4 whitespace-nowrap">
                  <span className="px-2 py-1 text-xs font-medium bg-gray-100 text-gray-600 rounded">
                    {profile.family}
                  </span>
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  h={profile.h_mm} × b={profile.b_mm} × t={profile.t_mm}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {(profile.Iy_mm4 / 1e6).toFixed(1)}×10⁶
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {(profile.Iz_mm4 / 1e6).toFixed(2)}×10⁶
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  S235 (fy = 235 MPa)
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-4 text-sm text-gray-500">
        Showing {filteredProfiles.length} of {profiles.length} profiles
      </div>
    </div>
  );
};

export default PurlinEnterprisePro;