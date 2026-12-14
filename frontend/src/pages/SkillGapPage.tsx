import React, { useEffect, useState, useMemo } from 'react';
import { useSearchParams, useNavigate, useLocation } from 'react-router-dom';
import {
  Target,
  CheckCircle2,
  XCircle,
  FolderGit2,
  ExternalLink,
  BookOpen,
  Sparkles,
  ShieldCheck,
  Brain,
  ChevronDown,
  AlertCircle,
  Info,
  GraduationCap,
  ArrowRight,
  Building2,
  HelpCircle,
  Search,
  Columns2,
  Rows3
} from 'lucide-react';
import { useProfile } from '../context/ProfileContext';
import { getSkillGap } from '../api/students';
import { getInternships } from '../api/internships';
import { NavigationHeader } from '../components/NavigationHeader';
import type {
  SkillGapResponse,
  Internship,
  RecommendedSkillItem,
  CoverageBreakdownItem
} from '../types';

const CHIP_PREVIEW_LIMIT = 6;

export const SkillGapPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { activeProfileId } = useProfile();

  const [internships, setInternships] = useState<Internship[]>([]);
  const [selectedInternshipId, setSelectedInternshipId] = useState<string>(
    searchParams.get('internship_id') || ''
  );

  const [skillGapData, setSkillGapData] = useState<SkillGapResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Skill Coverage chips show more/less state
  const [showAllMatched, setShowAllMatched] = useState<boolean>(false);
  const [showAllPartial, setShowAllPartial] = useState<boolean>(false);
  const [showAllMissing, setShowAllMissing] = useState<boolean>(false);

  // Required Skills Matrix category collapse state (Technical expanded by default)
  const [expandedCategories, setExpandedCategories] = useState<Set<string>>(
    new Set(['technical'])
  );

  // Search/Filter queries for quick discovery in collapsed sections
  const [matrixSearchQuery, setMatrixSearchQuery] = useState<string>('');
  const [resourceSearchQuery, setResourceSearchQuery] = useState<string>('');

  // Expandable learning resource accordions per skill
  const [expandedSkills, setExpandedSkills] = useState<Set<string>>(new Set());

  // Expandable coverage explanation details
  const [expandedDetails, setExpandedDetails] = useState<Set<string>>(new Set());

  // Desktop view layout toggle: Two-Column vs Stacked
  const [desktopLayout, setDesktopLayout] = useState<'two-column' | 'stacked'>('two-column');

  const toggleCategoryExpand = (catId: string) => {
    setExpandedCategories((prev) => {
      const next = new Set(prev);
      if (next.has(catId)) {
        next.delete(catId);
      } else {
        next.add(catId);
      }
      return next;
    });
  };

  const toggleSkillExpand = (skill: string) => {
    setExpandedSkills((prev) => {
      const next = new Set(prev);
      if (next.has(skill)) {
        next.delete(skill);
      } else {
        next.add(skill);
      }
      return next;
    });
  };

  const toggleDetailExpand = (key: string) => {
    setExpandedDetails((prev) => {
      const next = new Set(prev);
      if (next.has(key)) {
        next.delete(key);
      } else {
        next.add(key);
      }
      return next;
    });
  };

  const getPlatformBadgeClass = (platform?: string) => {
    const p = (platform || '').toLowerCase();
    if (p.includes('mdn')) return 'bg-blue-500/10 text-blue-300 border-blue-500/20';
    if (p.includes('w3schools')) return 'bg-emerald-500/10 text-emerald-300 border-emerald-500/20';
    if (p.includes('geeksforgeeks')) return 'bg-teal-500/10 text-teal-300 border-teal-500/20';
    if (p.includes('freecodecamp')) return 'bg-violet-500/10 text-violet-300 border-violet-500/20';
    if (p.includes('tutorialspoint')) return 'bg-amber-500/10 text-amber-300 border-amber-500/20';
    if (
      p.includes('oracle') ||
      p.includes('python') ||
      p.includes('react') ||
      p.includes('google') ||
      p.includes('official') ||
      p.includes('docs')
    ) {
      return 'bg-indigo-500/10 text-indigo-300 border-indigo-500/20';
    }
    return 'bg-slate-800 text-slate-300 border-slate-700/60';
  };

  // Sync selected ID when searchParams change from outside
  useEffect(() => {
    const paramId = searchParams.get('internship_id');
    if (paramId && paramId !== selectedInternshipId) {
      setSelectedInternshipId(paramId);
    }
  }, [searchParams]);

  // Load available internships list
  useEffect(() => {
    async function fetchList() {
      try {
        const list = await getInternships();
        setInternships(list);
        if (!selectedInternshipId && list.length > 0) {
          const initialId = list[0]._id || '';
          setSelectedInternshipId(initialId);
          setSearchParams({ internship_id: initialId }, { replace: true });
        }
      } catch (err) {
        console.warn('Could not load internships list:', err);
      }
    }
    fetchList();
  }, []);

  // Fetch skill gap report when profile or internship selection changes
  useEffect(() => {
    async function loadGap() {
      if (!activeProfileId || !selectedInternshipId) return;

      // Single source of truth: reset previous state immediately to prevent displaying stale results
      setSkillGapData(null);
      setLoading(true);
      setError(null);
      try {
        const res = await getSkillGap(activeProfileId, selectedInternshipId);
        setSkillGapData(res);
      } catch (err: any) {
        setError(err.message || 'Failed to fetch skill gap analysis');
      } finally {
        setLoading(false);
      }
    }
    loadGap();
  }, [activeProfileId, selectedInternshipId]);

  const selectedInternship = useMemo(
    () => internships.find((i) => i._id === selectedInternshipId),
    [internships, selectedInternshipId]
  );

  // Derived metrics and lists
  const totalRequiredSkills =
    skillGapData?.total_required_skills ?? (selectedInternship?.required_skills?.length || 0);
  const hasValidatedRequirements = totalRequiredSkills > 0;

  const matchedList: string[] = useMemo(() => {
    if (!skillGapData) return [];
    if (skillGapData.matched_skills_list && skillGapData.matched_skills_list.length > 0) {
      return skillGapData.matched_skills_list;
    }
    if (Array.isArray(skillGapData.matched_skills)) {
      return skillGapData.matched_skills as string[];
    }
    return (skillGapData.coverage_breakdown || [])
      .filter((i) => i.status === 'FULL')
      .map((i) => i.requirement);
  }, [skillGapData]);

  const matchedCount =
    typeof skillGapData?.matched_skills === 'number'
      ? skillGapData.matched_skills
      : matchedList.length;

  const partiallyCoveredList = skillGapData?.partially_covered_skills || [];
  const missingList = skillGapData?.missing_skills || [];

  // Group requirements from coverage_breakdown
  const breakdown: CoverageBreakdownItem[] = useMemo(
    () => skillGapData?.coverage_breakdown || [],
    [skillGapData]
  );

  const technicalRequirements = useMemo(() => {
    return breakdown.filter(
      (i) =>
        i.project_eligible ||
        i.category === 'technical_project_addressable' ||
        i.category === 'domain_project_addressable'
    );
  }, [breakdown]);

  const softRequirements = useMemo(() => {
    return breakdown.filter((i) => i.category === 'soft_skill');
  }, [breakdown]);

  const operationalRequirements = useMemo(() => {
    return breakdown.filter((i) => i.category === 'operational_workplace');
  }, [breakdown]);

  const otherRequirements = useMemo(() => {
    return breakdown.filter(
      (i) =>
        !i.project_eligible &&
        i.category !== 'technical_project_addressable' &&
        i.category !== 'domain_project_addressable' &&
        i.category !== 'soft_skill' &&
        i.category !== 'operational_workplace' &&
        i.category !== 'eligibility_criteria'
    );
  }, [breakdown]);

  // Eligibility criteria list
  const eligibilityList = useMemo(() => {
    if (skillGapData?.eligibility_requirements && skillGapData.eligibility_requirements.length > 0) {
      return skillGapData.eligibility_requirements;
    }
    if (
      selectedInternship?.eligibility_requirements &&
      selectedInternship.eligibility_requirements.length > 0
    ) {
      return selectedInternship.eligibility_requirements;
    }
    return breakdown.filter((i) => i.category === 'eligibility_criteria').map((i) => i.requirement);
  }, [skillGapData, selectedInternship, breakdown]);

  // Resolve recommended skills items with learning sources
  const resolvedRecommendedSkills: RecommendedSkillItem[] = useMemo(() => {
    if (!skillGapData) return [];
    if (
      Array.isArray(skillGapData.recommended_skills) &&
      skillGapData.recommended_skills.length > 0
    ) {
      if (typeof skillGapData.recommended_skills[0] === 'object') {
        return skillGapData.recommended_skills as RecommendedSkillItem[];
      }
    }
    if (skillGapData.classified_skills && skillGapData.classified_skills.length > 0) {
      return skillGapData.classified_skills
        .filter((c) => c.recommended_skill !== false)
        .map((c) => ({
          skill: c.canonical_skill || c.skill,
          category: c.category,
          learning_source_allowed: c.learning_source_allowed ?? true,
          learning_sources: c.learning_sources || [],
          project_eligible: c.project_eligible ?? false,
        }));
    }
    return [];
  }, [skillGapData]);

  const technicalRecommended = resolvedRecommendedSkills.filter(
    (item) =>
      item.project_eligible ||
      item.category === 'technical_project_addressable' ||
      item.category === 'domain_project_addressable'
  );
  const operationalRecommended = resolvedRecommendedSkills.filter(
    (item) => item.category === 'operational_workplace'
  );
  const softRecommended = resolvedRecommendedSkills.filter(
    (item) => item.category === 'soft_skill'
  );

  // Filtered requirements for matrix search
  const filterQuery = matrixSearchQuery.toLowerCase().trim();
  const filteredTechnical = useMemo(() => {
    if (!filterQuery) return technicalRequirements;
    return technicalRequirements.filter((i) =>
      i.requirement.toLowerCase().includes(filterQuery) ||
      (i.reason && i.reason.toLowerCase().includes(filterQuery)) ||
      (i.matched_by && i.matched_by.some((m) => m.toLowerCase().includes(filterQuery)))
    );
  }, [technicalRequirements, filterQuery]);

  const filteredOperational = useMemo(() => {
    if (!filterQuery) return operationalRequirements;
    return operationalRequirements.filter((i) =>
      i.requirement.toLowerCase().includes(filterQuery) ||
      (i.reason && i.reason.toLowerCase().includes(filterQuery))
    );
  }, [operationalRequirements, filterQuery]);

  const filteredSoft = useMemo(() => {
    if (!filterQuery) return softRequirements;
    return softRequirements.filter((i) => i.requirement.toLowerCase().includes(filterQuery));
  }, [softRequirements, filterQuery]);

  const filteredEligibility = useMemo(() => {
    if (!filterQuery) return eligibilityList;
    return eligibilityList.filter((e) => e.toLowerCase().includes(filterQuery));
  }, [eligibilityList, filterQuery]);

  const filteredOther = useMemo(() => {
    if (!filterQuery) return otherRequirements;
    return otherRequirements.filter((i) => i.requirement.toLowerCase().includes(filterQuery));
  }, [otherRequirements, filterQuery]);

  // Categories list for Matrix
  const matrixCategories = useMemo(() => {
    return [
      {
        id: 'technical',
        title: 'Technical & Domain Competencies',
        count: technicalRequirements.length,
        filteredCount: filteredTechnical.length,
        tag: 'Project-Addressable',
        tagColor: 'bg-indigo-500/10 text-indigo-300 border-indigo-500/20',
        icon: FolderGit2,
        iconColor: 'text-indigo-400',
        items: filteredTechnical,
        type: 'technical'
      },
      {
        id: 'operational',
        title: 'Operational & Workplace Skills',
        count: operationalRequirements.length,
        filteredCount: filteredOperational.length,
        tag: 'Workplace Tooling',
        tagColor: 'bg-amber-500/10 text-amber-300 border-amber-500/20',
        icon: ShieldCheck,
        iconColor: 'text-amber-400',
        items: filteredOperational,
        type: 'operational'
      },
      {
        id: 'soft',
        title: 'Soft & Interpersonal Skills',
        count: softRequirements.length,
        filteredCount: filteredSoft.length,
        tag: 'Behavioral',
        tagColor: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/20',
        icon: Brain,
        iconColor: 'text-emerald-400',
        items: filteredSoft,
        type: 'soft'
      },
      {
        id: 'eligibility',
        title: 'Eligibility & Academic Criteria',
        count: eligibilityList.length,
        filteredCount: filteredEligibility.length,
        tag: 'Host Employer Requisites',
        tagColor: 'bg-cyan-500/10 text-cyan-300 border-cyan-500/20',
        icon: GraduationCap,
        iconColor: 'text-cyan-400',
        items: filteredEligibility,
        type: 'eligibility'
      },
      ...(otherRequirements.length > 0
        ? [
            {
              id: 'other',
              title: 'Additional Stated Competencies',
              count: otherRequirements.length,
              filteredCount: filteredOther.length,
              tag: 'Other Requirements',
              tagColor: 'bg-slate-800 text-slate-300 border-slate-700/60',
              icon: Sparkles,
              iconColor: 'text-slate-400',
              items: filteredOther,
              type: 'other'
            }
          ]
        : [])
    ];
  }, [
    technicalRequirements,
    filteredTechnical,
    operationalRequirements,
    filteredOperational,
    softRequirements,
    filteredSoft,
    eligibilityList,
    filteredEligibility,
    otherRequirements,
    filteredOther
  ]);

  // Matrix expand all / collapse all
  const areAllCategoriesExpanded = useMemo(() => {
    return matrixCategories.every((cat) => expandedCategories.has(cat.id));
  }, [matrixCategories, expandedCategories]);

  const toggleAllCategories = () => {
    if (areAllCategoriesExpanded) {
      setExpandedCategories(new Set());
    } else {
      setExpandedCategories(new Set(matrixCategories.map((c) => c.id)));
    }
  };

  // Filtered Recommended skills for search
  const resourceQuery = resourceSearchQuery.toLowerCase().trim();
  const filteredTechRec = useMemo(() => {
    if (!resourceQuery) return technicalRecommended;
    return technicalRecommended.filter((item) =>
      item.skill.toLowerCase().includes(resourceQuery) ||
      (item.learning_sources &&
        item.learning_sources.some(
          (s) =>
            s.title.toLowerCase().includes(resourceQuery) ||
            s.platform.toLowerCase().includes(resourceQuery)
        ))
    );
  }, [technicalRecommended, resourceQuery]);

  const filteredOpRec = useMemo(() => {
    if (!resourceQuery) return operationalRecommended;
    return operationalRecommended.filter((item) =>
      item.skill.toLowerCase().includes(resourceQuery) ||
      (item.learning_sources &&
        item.learning_sources.some(
          (s) =>
            s.title.toLowerCase().includes(resourceQuery) ||
            s.platform.toLowerCase().includes(resourceQuery)
        ))
    );
  }, [operationalRecommended, resourceQuery]);

  const filteredSoftRec = useMemo(() => {
    if (!resourceQuery) return softRecommended;
    return softRecommended.filter((item) => item.skill.toLowerCase().includes(resourceQuery));
  }, [softRecommended, resourceQuery]);

  // Total actionable skills with learning sources
  const allActionableSkills = useMemo(() => {
    return [...filteredTechRec, ...filteredOpRec];
  }, [filteredTechRec, filteredOpRec]);

  const areAllResourcesExpanded = useMemo(() => {
    if (allActionableSkills.length === 0) return false;
    return allActionableSkills.every((item) => expandedSkills.has(item.skill));
  }, [allActionableSkills, expandedSkills]);

  const toggleAllResources = () => {
    if (areAllResourcesExpanded) {
      setExpandedSkills(new Set());
    } else {
      setExpandedSkills(new Set(allActionableSkills.map((item) => item.skill)));
    }
  };

  const originPath = location.state?.from;
  const originLabel = location.state?.fromLabel;

  const defaultBackTo = selectedInternshipId
    ? `/internships/${selectedInternshipId}`
    : '/internships';
  const defaultBackLabel = selectedInternshipId ? 'Back to Internship' : 'Back to Internships';

  const internshipName =
    selectedInternship?.display_role_title ||
    selectedInternship?.title ||
    skillGapData?.display_role_title ||
    skillGapData?.internship_title ||
    'Internship';

  const breadcrumbs =
    originLabel === 'Internship Details' || originLabel === 'Internships'
      ? [
          { label: 'Internships', to: '/internships' },
          {
            label: internshipName,
            to: selectedInternshipId ? `/internships/${selectedInternshipId}` : undefined
          },
          { label: 'Skill Gap Report' }
        ]
      : [
          { label: originLabel || 'Internships', to: originPath || '/internships' },
          { label: 'Skill Gap Report' }
        ];

  // Compact, unified navigation actions in NavigationHeader
  const headerActions = selectedInternshipId ? (
    <div className="flex items-center gap-1.5 sm:gap-2">
      <button
        type="button"
        onClick={() =>
          navigate(`/projects?internship_id=${selectedInternshipId}`, {
            state: {
              from: `/skill-gap?internship_id=${selectedInternshipId}`,
              fromLabel: 'Skill Gap Report',
              internshipId: selectedInternshipId
            }
          })
        }
        className="px-2.5 sm:px-3 py-1.5 rounded-xl text-xs font-semibold text-purple-300 hover:text-white bg-purple-500/10 hover:bg-purple-500/20 border border-purple-500/30 flex items-center gap-1.5 transition-colors cursor-pointer"
        title="View Recommended Projects for this internship"
      >
        <FolderGit2 className="w-3.5 h-3.5 text-purple-400" />
        <span className="hidden sm:inline">Projects</span>
        {(skillGapData?.project_addressable_missing_skills || []).length > 0 && (
          <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-purple-500/30 text-purple-200">
            {(skillGapData?.project_addressable_missing_skills || []).length}
          </span>
        )}
      </button>

      <button
        type="button"
        onClick={() =>
          navigate(`/what-if?internship_id=${selectedInternshipId}`, {
            state: {
              from: `/skill-gap?internship_id=${selectedInternshipId}`,
              fromLabel: 'Skill Gap Report',
              internshipId: selectedInternshipId
            }
          })
        }
        className="px-2.5 sm:px-3 py-1.5 rounded-xl text-xs font-semibold text-pink-300 hover:text-white bg-pink-500/10 hover:bg-pink-500/20 border border-pink-500/30 flex items-center gap-1.5 transition-colors cursor-pointer"
        title="Open What-If Simulator"
      >
        <Sparkles className="w-3.5 h-3.5 text-pink-400" />
        <span className="hidden sm:inline">What-If Lab</span>
      </button>

      <button
        type="button"
        onClick={() =>
          navigate(`/internships/${selectedInternshipId}`, {
            state: {
              from: `/skill-gap?internship_id=${selectedInternshipId}`,
              fromLabel: 'Skill Gap Report'
            }
          })
        }
        className="px-2.5 sm:px-3 py-1.5 rounded-xl text-xs font-semibold text-slate-300 hover:text-white bg-slate-900 hover:bg-slate-800 border border-slate-800 flex items-center gap-1.5 transition-colors cursor-pointer"
        title="View full internship details"
      >
        <span className="hidden sm:inline">Internship Details</span>
        <ExternalLink className="w-3.5 h-3.5 text-slate-400" />
      </button>
    </div>
  ) : null;

  return (
    <div className="space-y-4 pb-12">
      {/* CONTEXT-AWARE NAVIGATION HEADER & BREADCRUMBS */}
      <NavigationHeader
        backTo={defaultBackTo}
        backLabel={defaultBackLabel}
        breadcrumbs={breadcrumbs}
        actionRight={headerActions}
      />

      {/* HEADER BAR & INTERNSHIP SELECTOR */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl md:text-2xl font-extrabold font-heading text-white tracking-tight flex items-center gap-2">
            <Target className="w-6 h-6 text-amber-400 shrink-0" />
            <span>Skill Gap Report & Analysis</span>
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Competency evaluation, classified requirements, and verified learning resources.
          </p>
        </div>

        {/* SELECT TARGET INTERNSHIP POSITION DROPDOWN */}
        <div className="w-full md:w-80 shrink-0">
          <label className="block text-[10px] font-semibold text-slate-400 mb-1 uppercase tracking-wider">
            Target Opportunity
          </label>
          <select
            value={selectedInternshipId}
            onChange={(e) => {
              const newId = e.target.value;
              setSelectedInternshipId(newId);
              setSearchParams({ internship_id: newId });
              setSkillGapData(null);
            }}
            className="w-full px-3 py-2 bg-slate-900 border border-slate-700/80 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-amber-500 font-medium transition-colors cursor-pointer truncate"
          >
            {internships.map((item) => (
              <option key={item._id} value={item._id}>
                {item.display_role_title || item.title} — {item.company}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* LOADING STATE */}
      {loading ? (
        <div className="space-y-4 animate-pulse">
          <div className="h-32 bg-slate-900/60 rounded-2xl border border-slate-800" />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="h-56 bg-slate-900/60 rounded-2xl border border-slate-800" />
            <div className="h-56 bg-slate-900/60 rounded-2xl border border-slate-800" />
          </div>
        </div>
      ) : error ? (
        /* ERROR STATE */
        <div className="glass-card p-6 rounded-2xl text-center space-y-3 border border-rose-500/20">
          <AlertCircle className="w-8 h-8 text-rose-400 mx-auto" />
          <p className="text-rose-300 font-medium text-xs">{error}</p>
          <button
            type="button"
            onClick={() => navigate('/internships')}
            className="px-3.5 py-1.5 bg-slate-800 text-slate-200 rounded-xl text-xs font-semibold hover:bg-slate-700 transition-colors cursor-pointer"
          >
            Return to Internship Catalog
          </button>
        </div>
      ) : !skillGapData ? (
        /* EMPTY SELECTION STATE */
        <div className="glass-card p-10 rounded-2xl text-center space-y-2 border border-slate-800">
          <Target className="w-8 h-8 text-slate-500 mx-auto" />
          <p className="text-slate-400 text-xs">
            Select an internship position above to inspect your personalized skill gap breakdown.
          </p>
        </div>
      ) : (
        <>
          {/* SECTION 1: COMPACT READINESS SUMMARY & SKILL COVERAGE */}
          <div className="glass-card p-4 sm:p-5 rounded-2xl border border-slate-800 space-y-3.5 shadow-xl">
            {/* Top Row: Role title, company, candidate, domain */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 pb-2.5 border-b border-slate-800/80">
              <div className="space-y-1 min-w-0">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="text-[11px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-md bg-amber-500/10 text-amber-300 border border-amber-500/20 truncate">
                    Role: {skillGapData.display_role_title || skillGapData.internship_title}
                  </span>
                  {skillGapData.display_role_title &&
                    skillGapData.display_role_title !== skillGapData.internship_title && (
                      <span className="text-[10px] text-slate-400 font-mono">
                        ({skillGapData.internship_title})
                      </span>
                    )}
                  {selectedInternship?.domain && (
                    <span className="text-[10px] font-semibold px-2 py-0.5 rounded-md bg-slate-800/90 text-slate-300 border border-slate-700/60">
                      {selectedInternship.domain}
                    </span>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
                  <span className="flex items-center gap-1 font-semibold text-slate-200">
                    <Building2 className="w-3.5 h-3.5 text-indigo-400" />
                    {skillGapData.company}
                  </span>
                  <span>•</span>
                  <span>
                    Candidate: <strong className="text-slate-200">{skillGapData.student_name}</strong>
                  </span>
                  {skillGapData.internship_id && (
                    <>
                      <span>•</span>
                      <span className="font-mono text-[10px] text-slate-500">
                        ID: {skillGapData.internship_id}
                      </span>
                    </>
                  )}
                </div>
              </div>

              {/* View Layout Toggle (Desktop) */}
              <div className="hidden lg:flex items-center gap-1 bg-slate-900/90 p-1 rounded-xl border border-slate-800 self-start sm:self-auto shrink-0">
                <button
                  type="button"
                  onClick={() => setDesktopLayout('two-column')}
                  className={`px-2 py-1 rounded-lg text-xs font-medium flex items-center gap-1 transition-colors cursor-pointer ${
                    desktopLayout === 'two-column'
                      ? 'bg-indigo-600/30 text-indigo-200 border border-indigo-500/30'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                  title="Side-by-side two column layout on desktop"
                >
                  <Columns2 className="w-3.5 h-3.5" />
                  <span>Columns</span>
                </button>
                <button
                  type="button"
                  onClick={() => setDesktopLayout('stacked')}
                  className={`px-2 py-1 rounded-lg text-xs font-medium flex items-center gap-1 transition-colors cursor-pointer ${
                    desktopLayout === 'stacked'
                      ? 'bg-indigo-600/30 text-indigo-200 border border-indigo-500/30'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                  title="Full width stacked layout on desktop"
                >
                  <Rows3 className="w-3.5 h-3.5" />
                  <span>Stacked</span>
                </button>
              </div>
            </div>

            {/* COMPACT METRICS GRID */}
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 sm:gap-2.5">
              {/* Readiness Score */}
              <div className="p-2.5 bg-slate-900/90 border border-slate-800 rounded-xl flex flex-col items-center justify-center text-center shadow-sm">
                <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                  Readiness
                </span>
                <div
                  className={`text-xl sm:text-2xl font-black font-heading ${
                    hasValidatedRequirements && typeof skillGapData.readiness_score === 'number'
                      ? skillGapData.readiness_score >= 70
                        ? 'text-emerald-400'
                        : skillGapData.readiness_score >= 40
                        ? 'text-amber-400'
                        : 'text-rose-400'
                      : 'text-slate-400'
                  }`}
                >
                  {hasValidatedRequirements && typeof skillGapData.readiness_score === 'number'
                    ? `${skillGapData.readiness_score}%`
                    : 'N/A'}
                </div>
                <span className="text-[10px] text-slate-400 font-medium">
                  {hasValidatedRequirements ? 'Score' : 'Not Specified'}
                </span>
              </div>

              {/* Total Required */}
              <div className="p-2.5 bg-slate-900/90 border border-slate-800 rounded-xl flex flex-col items-center justify-center text-center shadow-sm">
                <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                  Total Required
                </span>
                <div className="text-xl sm:text-2xl font-black font-heading text-slate-100">
                  {hasValidatedRequirements ? totalRequiredSkills : '—'}
                </div>
                <span className="text-[10px] text-slate-400 font-medium">Competencies</span>
              </div>

              {/* Matched */}
              <div className="p-2.5 bg-emerald-950/20 border border-emerald-500/25 rounded-xl flex flex-col items-center justify-center text-center shadow-sm">
                <span className="text-[10px] uppercase font-bold text-emerald-400 tracking-wider flex items-center gap-1">
                  <CheckCircle2 className="w-3 h-3" /> Matched
                </span>
                <div className="text-xl sm:text-2xl font-black font-heading text-emerald-400">
                  {hasValidatedRequirements ? matchedCount : '—'}
                </div>
                <span className="text-[10px] text-emerald-300/70 font-medium">Full Coverage</span>
              </div>

              {/* Partial */}
              <div className="p-2.5 bg-amber-950/20 border border-amber-500/25 rounded-xl flex flex-col items-center justify-center text-center shadow-sm">
                <span className="text-[10px] uppercase font-bold text-amber-400 tracking-wider flex items-center gap-1">
                  <Info className="w-3 h-3" /> Partial
                </span>
                <div className="text-xl sm:text-2xl font-black font-heading text-amber-400">
                  {hasValidatedRequirements ? partiallyCoveredList.length : '—'}
                </div>
                <span className="text-[10px] text-amber-300/70 font-medium">Related Skills</span>
              </div>

              {/* Missing */}
              <div className="col-span-2 sm:col-span-1 p-2.5 bg-rose-950/20 border border-rose-500/25 rounded-xl flex flex-col items-center justify-center text-center shadow-sm">
                <span className="text-[10px] uppercase font-bold text-rose-400 tracking-wider flex items-center gap-1">
                  <XCircle className="w-3 h-3" /> Missing
                </span>
                <div className="text-xl sm:text-2xl font-black font-heading text-rose-400">
                  {hasValidatedRequirements ? missingList.length : '—'}
                </div>
                <span className="text-[10px] text-rose-300/70 font-medium">Gaps to Bridge</span>
              </div>
            </div>

            {/* PROGRESS VISUALIZATION BAR */}
            <div className="space-y-1.5 pt-1">
              <div className="flex items-center justify-between text-xs">
                <span className="text-slate-400 font-medium">Overall Requirements Coverage</span>
                <span className="text-indigo-400 font-bold font-mono">
                  {hasValidatedRequirements
                    ? typeof skillGapData.readiness_score === 'number'
                      ? `${skillGapData.readiness_score}%`
                      : `${Math.round((matchedCount / totalRequiredSkills) * 100)}%`
                    : 'Requirements Unavailable'}
                </span>
              </div>
              <div className="w-full h-2 bg-slate-950 rounded-full overflow-hidden p-0.5 border border-slate-800">
                <div
                  className="h-full bg-gradient-to-r from-emerald-500 via-indigo-500 to-amber-500 rounded-full transition-all duration-500"
                  style={{
                    width: `${
                      hasValidatedRequirements
                        ? typeof skillGapData.readiness_score === 'number'
                          ? Math.min(skillGapData.readiness_score, 100)
                          : Math.min((matchedCount / totalRequiredSkills) * 100, 100)
                        : 0
                    }%`,
                  }}
                />
              </div>
            </div>

            {/* COMPACT SKILL COVERAGE CHIPS: MATCHED, PARTIAL, MISSING */}
            {hasValidatedRequirements ? (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5 pt-1.5">
                {/* 1. FULLY MATCHED CHIPS */}
                <div className="p-3 bg-emerald-950/20 rounded-xl border border-emerald-500/25 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-bold text-emerald-400 flex items-center gap-1.5 uppercase tracking-wider">
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                      Matched ({matchedCount})
                    </span>
                    <span className="text-[9px] bg-emerald-500/10 text-emerald-300 px-1.5 py-0.2 rounded font-semibold border border-emerald-500/20">
                      Full Coverage
                    </span>
                  </div>

                  {matchedList.length === 0 ? (
                    <p className="text-xs text-slate-500 italic">No exact matches found yet.</p>
                  ) : (
                    <div className="space-y-1.5">
                      <div className="flex flex-wrap gap-1">
                        {(showAllMatched
                          ? matchedList
                          : matchedList.slice(0, CHIP_PREVIEW_LIMIT)
                        ).map((skill) => (
                          <span
                            key={skill}
                            className="px-2 py-0.5 text-[11px] font-medium bg-emerald-500/10 text-emerald-200 border border-emerald-500/25 rounded-md inline-flex items-center gap-1"
                          >
                            <span>✓</span>
                            <span>{skill}</span>
                          </span>
                        ))}
                      </div>

                      {matchedList.length > CHIP_PREVIEW_LIMIT && (
                        <button
                          type="button"
                          onClick={() => setShowAllMatched((prev) => !prev)}
                          className="text-[11px] font-medium text-emerald-400 hover:text-emerald-300 transition-colors flex items-center gap-1 cursor-pointer pt-0.5"
                        >
                          <span>
                            {showAllMatched
                              ? 'Show less'
                              : `+${matchedList.length - CHIP_PREVIEW_LIMIT} more (Show all)`}
                          </span>
                          <ChevronDown
                            className={`w-3 h-3 transition-transform ${
                              showAllMatched ? 'rotate-180' : ''
                            }`}
                          />
                        </button>
                      )}
                    </div>
                  )}
                </div>

                {/* 2. PARTIALLY COVERED CHIPS */}
                <div className="p-3 bg-amber-950/20 rounded-xl border border-amber-500/25 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-bold text-amber-400 flex items-center gap-1.5 uppercase tracking-wider">
                      <Info className="w-3.5 h-3.5 text-amber-400" />
                      Partially Covered ({partiallyCoveredList.length})
                    </span>
                    <span className="text-[9px] bg-amber-500/10 text-amber-300 px-1.5 py-0.2 rounded font-semibold border border-amber-500/20">
                      Related Skills
                    </span>
                  </div>

                  {partiallyCoveredList.length === 0 ? (
                    <p className="text-xs text-slate-500 italic">No partial coverage relationships.</p>
                  ) : (
                    <div className="space-y-1.5">
                      <div className="flex flex-wrap gap-1">
                        {(showAllPartial
                          ? partiallyCoveredList
                          : partiallyCoveredList.slice(0, CHIP_PREVIEW_LIMIT)
                        ).map((skill) => (
                          <span
                            key={skill}
                            className="px-2 py-0.5 text-[11px] font-medium bg-amber-500/10 text-amber-200 border border-amber-500/25 rounded-md inline-flex items-center gap-1"
                          >
                            <span>~</span>
                            <span>{skill}</span>
                          </span>
                        ))}
                      </div>

                      {partiallyCoveredList.length > CHIP_PREVIEW_LIMIT && (
                        <button
                          type="button"
                          onClick={() => setShowAllPartial((prev) => !prev)}
                          className="text-[11px] font-medium text-amber-400 hover:text-amber-300 transition-colors flex items-center gap-1 cursor-pointer pt-0.5"
                        >
                          <span>
                            {showAllPartial
                              ? 'Show less'
                              : `+${partiallyCoveredList.length - CHIP_PREVIEW_LIMIT} more (Show all)`}
                          </span>
                          <ChevronDown
                            className={`w-3 h-3 transition-transform ${
                              showAllPartial ? 'rotate-180' : ''
                            }`}
                          />
                        </button>
                      )}
                    </div>
                  )}
                </div>

                {/* 3. MISSING GAPS CHIPS */}
                <div className="p-3 bg-rose-950/20 rounded-xl border border-rose-500/25 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-bold text-rose-400 flex items-center gap-1.5 uppercase tracking-wider">
                      <XCircle className="w-3.5 h-3.5 text-rose-400" />
                      Missing Gaps ({missingList.length})
                    </span>
                    <span className="text-[9px] bg-rose-500/10 text-rose-300 px-1.5 py-0.2 rounded font-semibold border border-rose-500/20">
                      Action Required
                    </span>
                  </div>

                  {missingList.length === 0 ? (
                    <p className="text-xs text-emerald-400 font-medium">No missing gaps!</p>
                  ) : (
                    <div className="space-y-1.5">
                      <div className="flex flex-wrap gap-1">
                        {(showAllMissing
                          ? missingList
                          : missingList.slice(0, CHIP_PREVIEW_LIMIT)
                        ).map((skill) => (
                          <span
                            key={skill}
                            className="px-2 py-0.5 text-[11px] font-medium bg-rose-500/10 text-rose-200 border border-rose-500/25 rounded-md inline-flex items-center gap-1"
                          >
                            <span>✗</span>
                            <span>{skill}</span>
                          </span>
                        ))}
                      </div>

                      {missingList.length > CHIP_PREVIEW_LIMIT && (
                        <button
                          type="button"
                          onClick={() => setShowAllMissing((prev) => !prev)}
                          className="text-[11px] font-medium text-rose-400 hover:text-rose-300 transition-colors flex items-center gap-1 cursor-pointer pt-0.5"
                        >
                          <span>
                            {showAllMissing
                              ? 'Show less'
                              : `+${missingList.length - CHIP_PREVIEW_LIMIT} more (Show all)`}
                          </span>
                          <ChevronDown
                            className={`w-3 h-3 transition-transform ${
                              showAllMissing ? 'rotate-180' : ''
                            }`}
                          />
                        </button>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ) : (
              /* NOTICE WHEN REQUIREMENTS UNAVAILABLE */
              <div className="p-3.5 bg-slate-900/90 rounded-xl border border-slate-800 flex items-start gap-2.5 text-slate-300">
                <AlertCircle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                <div className="space-y-1">
                  <strong className="text-xs font-semibold text-slate-200 block">
                    Requirements Unavailable in Job Description
                  </strong>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    This internship listing did not provide verified required skills in its source description.
                    You can still explore recommended projects or simulate skill additions in the What-If lab.
                  </p>
                </div>
              </div>
            )}
          </div>

          {/* MAIN REPORT BODY: RESPONSIVE TWO-COLUMN OR STACKED LAYOUT */}
          <div
            className={
              desktopLayout === 'two-column'
                ? 'grid grid-cols-1 lg:grid-cols-2 gap-4 items-start'
                : 'space-y-4'
            }
          >
            {/* COLUMN 1: COLLAPSIBLE REQUIRED SKILLS MATRIX */}
            <div className="glass-card p-4 sm:p-5 rounded-2xl border border-slate-800 space-y-3.5 shadow-xl">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 pb-2.5 border-b border-slate-800/80">
                <div>
                  <h3 className="text-base font-bold font-heading text-slate-100 flex items-center gap-2">
                    <ShieldCheck className="w-4 h-4 text-indigo-400" />
                    <span>Required Skills Matrix</span>
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    All candidate requirements classified across domains.
                  </p>
                </div>

                {hasValidatedRequirements && (
                  <div className="flex items-center gap-2 self-start sm:self-auto shrink-0">
                    <button
                      type="button"
                      onClick={toggleAllCategories}
                      className="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 text-slate-300 text-[11px] font-semibold rounded-lg border border-slate-800 transition-colors cursor-pointer"
                    >
                      {areAllCategoriesExpanded ? 'Collapse All' : 'Expand All'}
                    </button>
                  </div>
                )}
              </div>

              {/* SEARCH / FILTER INPUT FOR DISCOVERABILITY IN COLLAPSIBLE MATRIX */}
              {hasValidatedRequirements && (
                <div className="relative">
                  <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    value={matrixSearchQuery}
                    onChange={(e) => setMatrixSearchQuery(e.target.value)}
                    placeholder="Search or filter matrix requirements..."
                    className="w-full pl-8 pr-3 py-1.5 bg-slate-900/90 border border-slate-800 rounded-xl text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500/50 transition-colors"
                  />
                  {matrixSearchQuery && (
                    <button
                      type="button"
                      onClick={() => setMatrixSearchQuery('')}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300 text-xs cursor-pointer"
                    >
                      ✕
                    </button>
                  )}
                </div>
              )}

              {!hasValidatedRequirements ? (
                <div className="p-6 bg-slate-900/60 border border-slate-800 rounded-xl text-center space-y-1.5">
                  <AlertCircle className="w-6 h-6 text-amber-400 mx-auto" />
                  <h4 className="text-xs font-bold text-slate-200">No Verified Requirements Extracted</h4>
                  <p className="text-[11px] text-slate-400 max-w-sm mx-auto">
                    The listing provider did not specify technical competencies for this position.
                  </p>
                </div>
              ) : (
                <div className="space-y-2.5">
                  {matrixCategories.map((category) => {
                    const isExpanded =
                      Boolean(matrixSearchQuery.trim()) || expandedCategories.has(category.id);
                    const CategoryIcon = category.icon;
                    const items = category.items as any[];

                    if (matrixSearchQuery.trim() && items.length === 0) {
                      return null;
                    }

                    return (
                      <div
                        key={category.id}
                        className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden transition-all duration-200"
                      >
                        {/* CATEGORY ACCORDION HEADER BUTTON */}
                        <button
                          type="button"
                          onClick={() => toggleCategoryExpand(category.id)}
                          aria-expanded={isExpanded}
                          className="w-full px-3.5 py-2.5 flex items-center justify-between gap-2.5 text-left hover:bg-slate-800/50 transition-colors cursor-pointer"
                        >
                          <div className="flex items-center gap-2 min-w-0">
                            <CategoryIcon className={`w-4 h-4 shrink-0 ${category.iconColor}`} />
                            <span className="text-xs font-bold text-slate-200 truncate">
                              {category.title}
                            </span>
                            <span className="text-[10px] font-bold px-1.5 py-0.2 rounded bg-slate-800 text-slate-300 border border-slate-700/60 shrink-0">
                              {matrixSearchQuery.trim()
                                ? `${category.filteredCount}/${category.count}`
                                : category.count}
                            </span>
                          </div>

                          <div className="flex items-center gap-2 shrink-0">
                            <span
                              className={`hidden sm:inline-block text-[10px] font-mono px-2 py-0.5 rounded border ${category.tagColor}`}
                            >
                              {category.tag}
                            </span>
                            <ChevronDown
                              className={`w-3.5 h-3.5 text-slate-400 transition-transform duration-200 ${
                                isExpanded ? 'rotate-180' : ''
                              }`}
                            />
                          </div>
                        </button>

                        {/* CATEGORY ACCORDION BODY */}
                        {isExpanded && (
                          <div className="p-3 bg-slate-950/60 border-t border-slate-800/80 space-y-2">
                            {items.length === 0 ? (
                              <p className="text-xs text-slate-500 italic py-1">
                                {matrixSearchQuery.trim()
                                  ? 'No matching requirements found in this category.'
                                  : 'No requirements specified in this category.'}
                              </p>
                            ) : category.type === 'technical' ? (
                              /* 1. TECHNICAL ITEMS */
                              <div className="space-y-2">
                                {items.map((item: CoverageBreakdownItem) => {
                                  const isFull = item.status === 'FULL';
                                  const isPartial = item.status === 'PARTIAL';
                                  const isUnverified =
                                    item.status === 'UNVERIFIED_MISSING' ||
                                    (item.category === 'unknown' && item.status !== 'FULL');
                                  const detailKey = `tech_${item.requirement}`;
                                  const isDetailOpen = expandedDetails.has(detailKey);

                                  return (
                                    <div
                                      key={item.requirement}
                                      className={`p-2.5 rounded-xl border transition-all ${
                                        isFull
                                          ? 'bg-emerald-500/5 border-emerald-500/20'
                                          : isPartial
                                          ? 'bg-amber-500/5 border-amber-500/20'
                                          : isUnverified
                                          ? 'bg-amber-500/5 border-amber-500/20'
                                          : 'bg-rose-500/5 border-rose-500/20'
                                      }`}
                                    >
                                      <div className="flex items-center justify-between gap-2">
                                        <div className="flex items-center gap-2 min-w-0">
                                          {isFull ? (
                                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                                          ) : isPartial ? (
                                            <Info className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                                          ) : isUnverified ? (
                                            <HelpCircle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                                          ) : (
                                            <XCircle className="w-3.5 h-3.5 text-rose-400 shrink-0" />
                                          )}
                                          <span
                                            className="text-xs font-semibold text-slate-100 truncate"
                                            title={item.requirement}
                                          >
                                            {item.requirement}
                                          </span>
                                        </div>

                                        <div className="flex items-center gap-1.5 shrink-0">
                                          <span
                                            className={`text-[10px] font-bold px-2 py-0.5 rounded border ${
                                              isFull
                                                ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/25'
                                                : isPartial
                                                ? 'bg-amber-500/15 text-amber-300 border-amber-500/25'
                                                : isUnverified
                                                ? 'bg-amber-500/15 text-amber-300 border-amber-500/25'
                                                : 'bg-rose-500/15 text-rose-300 border-rose-500/25'
                                            }`}
                                          >
                                            {isFull
                                              ? '✓ Matched'
                                              : isPartial
                                              ? '~ Partial'
                                              : isUnverified
                                              ? '? Unverified Gap'
                                              : '✗ Missing'}
                                          </span>

                                          {item.reason && (
                                            <button
                                              type="button"
                                              onClick={() => toggleDetailExpand(detailKey)}
                                              className={`p-1 rounded text-slate-400 hover:text-slate-200 transition-colors cursor-pointer ${
                                                isDetailOpen ? 'text-indigo-300 bg-indigo-500/10' : ''
                                              }`}
                                              title={
                                                isDetailOpen
                                                  ? 'Hide coverage details'
                                                  : 'View coverage details'
                                              }
                                              aria-expanded={isDetailOpen}
                                            >
                                              <HelpCircle className="w-3.5 h-3.5" />
                                            </button>
                                          )}
                                        </div>
                                      </div>

                                      {/* EXPANDABLE REASON & DETAILS */}
                                      {isDetailOpen && item.reason && (
                                        <div className="mt-2 pt-1.5 border-t border-slate-800/80 text-[11px] text-slate-300 space-y-1">
                                          <p className="leading-relaxed text-slate-400">{item.reason}</p>
                                          {item.matched_by && item.matched_by.length > 0 && (
                                            <p className="text-[10px] text-emerald-400 font-medium">
                                              Satisfied by: {item.matched_by.join(', ')}
                                            </p>
                                          )}
                                          {item.missing_subskills && item.missing_subskills.length > 0 && (
                                            <p className="text-[10px] text-amber-400 font-medium">
                                              Missing components: {item.missing_subskills.join(', ')}
                                            </p>
                                          )}
                                        </div>
                                      )}
                                    </div>
                                  );
                                })}
                              </div>
                            ) : category.type === 'operational' ? (
                              /* 2. OPERATIONAL ITEMS */
                              <div className="space-y-2">
                                {items.map((item: CoverageBreakdownItem) => {
                                  const isFull = item.status === 'FULL';
                                  const isPartial = item.status === 'PARTIAL';
                                  const isUnverified =
                                    item.status === 'UNVERIFIED_MISSING' ||
                                    (item.category === 'unknown' && item.status !== 'FULL');
                                  const detailKey = `op_${item.requirement}`;
                                  const isDetailOpen = expandedDetails.has(detailKey);

                                  return (
                                    <div
                                      key={item.requirement}
                                      className={`p-2.5 rounded-xl border transition-all ${
                                        isFull
                                          ? 'bg-emerald-500/5 border-emerald-500/20'
                                          : isPartial
                                          ? 'bg-amber-500/5 border-amber-500/20'
                                          : isUnverified
                                          ? 'bg-amber-500/5 border-amber-500/20'
                                          : 'bg-rose-500/5 border-rose-500/20'
                                      }`}
                                    >
                                      <div className="flex items-center justify-between gap-2">
                                        <div className="flex items-center gap-2 min-w-0">
                                          {isFull ? (
                                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                                          ) : isPartial ? (
                                            <Info className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                                          ) : isUnverified ? (
                                            <HelpCircle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                                          ) : (
                                            <XCircle className="w-3.5 h-3.5 text-rose-400 shrink-0" />
                                          )}
                                          <span
                                            className="text-xs font-semibold text-slate-100 truncate"
                                            title={item.requirement}
                                          >
                                            {item.requirement}
                                          </span>
                                        </div>

                                        <div className="flex items-center gap-1.5 shrink-0">
                                          <span
                                            className={`text-[10px] font-bold px-2 py-0.5 rounded border ${
                                              isFull
                                                ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/25'
                                                : isPartial
                                                ? 'bg-amber-500/15 text-amber-300 border-amber-500/25'
                                                : isUnverified
                                                ? 'bg-amber-500/15 text-amber-300 border-amber-500/25'
                                                : 'bg-rose-500/15 text-rose-300 border-rose-500/25'
                                            }`}
                                          >
                                            {isFull
                                              ? '✓ Matched'
                                              : isPartial
                                              ? '~ Partial'
                                              : isUnverified
                                              ? '? Unverified Gap'
                                              : '✗ Missing'}
                                          </span>

                                          {item.reason && (
                                            <button
                                              type="button"
                                              onClick={() => toggleDetailExpand(detailKey)}
                                              className={`p-1 rounded text-slate-400 hover:text-slate-200 transition-colors cursor-pointer ${
                                                isDetailOpen ? 'text-amber-300 bg-amber-500/10' : ''
                                              }`}
                                              title={
                                                isDetailOpen
                                                  ? 'Hide coverage details'
                                                  : 'View coverage details'
                                              }
                                              aria-expanded={isDetailOpen}
                                            >
                                              <HelpCircle className="w-3.5 h-3.5" />
                                            </button>
                                          )}
                                        </div>
                                      </div>

                                      {isDetailOpen && item.reason && (
                                        <div className="mt-2 pt-1.5 border-t border-slate-800/80 text-[11px] text-slate-300 space-y-1">
                                          <p className="leading-relaxed text-slate-400">{item.reason}</p>
                                          {item.matched_by && item.matched_by.length > 0 && (
                                            <p className="text-[10px] text-emerald-400 font-medium">
                                              Satisfied by: {item.matched_by.join(', ')}
                                            </p>
                                          )}
                                        </div>
                                      )}
                                    </div>
                                  );
                                })}
                              </div>
                            ) : category.type === 'soft' ? (
                              /* 3. SOFT SKILLS ITEMS */
                              <div className="space-y-2">
                                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                                  {items.map((item: CoverageBreakdownItem) => {
                                    const isFull = item.status === 'FULL';
                                    return (
                                      <div
                                        key={item.requirement}
                                        className={`p-2.5 rounded-xl border flex items-center justify-between gap-2 ${
                                          isFull
                                            ? 'bg-emerald-500/5 border-emerald-500/20'
                                            : 'bg-slate-900/80 border-slate-800'
                                        }`}
                                      >
                                        <span className="text-xs font-medium text-slate-200 truncate">
                                          • {item.requirement}
                                        </span>
                                        <span
                                          className={`text-[10px] font-semibold px-2 py-0.5 rounded border shrink-0 ${
                                            isFull
                                              ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/25'
                                              : 'bg-slate-800 text-slate-400 border-slate-700/60'
                                          }`}
                                        >
                                          {isFull ? '✓ Demonstrated' : 'Awareness Focus'}
                                        </span>
                                      </div>
                                    );
                                  })}
                                </div>
                                <p className="text-[11px] text-slate-500 pt-0.5 italic">
                                  Soft skills are highlighted for candidate interview readiness. Programming projects
                                  and external URLs are not mapped to behavioral skills.
                                </p>
                              </div>
                            ) : category.type === 'eligibility' ? (
                              /* 4. ELIGIBILITY ITEMS */
                              <ul className="space-y-1.5">
                                {items.map((el: string) => (
                                  <li
                                    key={el}
                                    className="p-2.5 bg-slate-900/80 rounded-xl border border-slate-800 text-xs text-slate-300 flex items-center gap-2"
                                  >
                                    <GraduationCap className="w-4 h-4 text-cyan-400 shrink-0" />
                                    <span>{el}</span>
                                  </li>
                                ))}
                              </ul>
                            ) : (
                              /* 5. ADDITIONAL UNCLASSIFIED ITEMS */
                              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                                {items.map((item: CoverageBreakdownItem) => (
                                  <div
                                    key={item.requirement}
                                    className="p-2.5 bg-slate-900/80 rounded-xl border border-slate-800 flex items-center justify-between gap-2"
                                  >
                                    <span className="text-xs text-slate-200 truncate">
                                      • {item.requirement}
                                    </span>
                                    <span className="text-[10px] bg-slate-800 text-slate-400 px-2 py-0.5 rounded font-mono border border-slate-700/60 shrink-0">
                                      {item.status}
                                    </span>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            {/* COLUMN 2: COLLAPSIBLE RECOMMENDED SKILLS & VERIFIED RESOURCES */}
            <div className="glass-card p-4 sm:p-5 rounded-2xl border border-slate-800 space-y-3.5 shadow-xl">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 pb-2.5 border-b border-slate-800/80">
                <div>
                  <h3 className="text-base font-bold font-heading text-slate-100 flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-amber-400" />
                    <span>Recommended Skills & Resources</span>
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Actionable paths prioritizing verified documentation and tutorials.
                  </p>
                </div>

                <div className="flex items-center gap-2 self-start sm:self-auto shrink-0">
                  {allActionableSkills.length > 0 && (
                    <button
                      type="button"
                      onClick={toggleAllResources}
                      className="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 text-slate-300 text-[11px] font-semibold rounded-lg border border-slate-800 transition-colors cursor-pointer"
                    >
                      {areAllResourcesExpanded ? 'Collapse All' : 'Expand All'}
                    </button>
                  )}
                  <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-lg bg-amber-500/10 text-amber-300 border border-amber-500/20">
                    {resolvedRecommendedSkills.length} to Improve
                  </span>
                </div>
              </div>

              {/* RESOURCE SEARCH / FILTER INPUT */}
              {resolvedRecommendedSkills.length > 0 && (
                <div className="relative">
                  <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    value={resourceSearchQuery}
                    onChange={(e) => setResourceSearchQuery(e.target.value)}
                    placeholder="Search recommended skills, topics, or platforms..."
                    className="w-full pl-8 pr-3 py-1.5 bg-slate-900/90 border border-slate-800 rounded-xl text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-amber-500/50 transition-colors"
                  />
                  {resourceSearchQuery && (
                    <button
                      type="button"
                      onClick={() => setResourceSearchQuery('')}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300 text-xs cursor-pointer"
                    >
                      ✕
                    </button>
                  )}
                </div>
              )}

              {resolvedRecommendedSkills.length === 0 ? (
                <div className="p-5 bg-emerald-950/20 border border-emerald-500/25 rounded-xl text-center space-y-1">
                  <CheckCircle2 className="w-5 h-5 text-emerald-400 mx-auto" />
                  <h4 className="text-xs font-bold text-emerald-300">Complete Requirement Coverage!</h4>
                  <p className="text-[11px] text-slate-400">
                    Your profile matches all verified requirements for this opportunity. No additional skill recommendations are required.
                  </p>
                </div>
              ) : (
                <div className="space-y-3.5">
                  {/* TECHNICAL COMPETENCIES ACCORDION LIST */}
                  {filteredTechRec.length > 0 && (
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-indigo-300 font-bold text-xs">
                        <span className="flex items-center gap-1.5">
                          <FolderGit2 className="w-3.5 h-3.5 text-indigo-400" />
                          <span>Technical Competencies ({filteredTechRec.length})</span>
                        </span>
                        <span className="text-[10px] bg-indigo-500/10 text-indigo-300 px-1.5 py-0.2 rounded font-mono border border-indigo-500/20">
                          Project-Addressable
                        </span>
                      </div>

                      <div className="space-y-2">
                        {filteredTechRec.map((item) => {
                          const sources = item.learning_sources || [];
                          const isExpanded =
                            Boolean(resourceSearchQuery.trim()) || expandedSkills.has(item.skill);

                          return (
                            <div
                              key={item.skill}
                              className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden transition-all duration-200"
                            >
                              {/* ACCORDION ROW HEADER */}
                              <button
                                type="button"
                                onClick={() => toggleSkillExpand(item.skill)}
                                aria-expanded={isExpanded}
                                className="w-full px-3.5 py-2.5 flex items-center justify-between gap-2.5 text-left hover:bg-slate-800/50 transition-colors cursor-pointer"
                              >
                                <div className="flex items-center gap-2 min-w-0">
                                  <span className="w-2 h-2 rounded-full bg-indigo-400 shrink-0" />
                                  <span className="text-xs font-bold text-slate-100 truncate">
                                    {item.skill}
                                  </span>
                                  <span className="text-[10px] bg-indigo-500/10 text-indigo-300 px-1.5 py-0.2 rounded font-semibold border border-indigo-500/20 shrink-0">
                                    {item.category === 'domain_project_addressable'
                                      ? 'Domain'
                                      : 'Technical'}
                                  </span>
                                </div>

                                <div className="flex items-center gap-2 shrink-0">
                                  <span
                                    className={`text-[10px] font-semibold px-2 py-0.5 rounded-md flex items-center gap-1 border ${
                                      sources.length > 0
                                        ? 'bg-slate-800 text-slate-300 border-slate-700/60'
                                        : 'bg-slate-900 text-slate-500 border-slate-800'
                                    }`}
                                  >
                                    <BookOpen className="w-3 h-3 text-indigo-400" />
                                    <span>
                                      {sources.length}{' '}
                                      {sources.length === 1 ? 'Resource' : 'Resources'}
                                    </span>
                                  </span>
                                  <ChevronDown
                                    className={`w-3.5 h-3.5 text-slate-400 transition-transform duration-200 ${
                                      isExpanded ? 'rotate-180' : ''
                                    }`}
                                  />
                                </div>
                              </button>

                              {/* ACCORDION ROW BODY */}
                              {isExpanded && (
                                <div className="p-3 bg-slate-950/70 border-t border-slate-800/80 space-y-2">
                                  {sources.length > 0 ? (
                                    <div className="space-y-1.5">
                                      {sources.map((src) => (
                                        <div
                                          key={src.url}
                                          className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs bg-slate-900/90 p-2.5 rounded-lg border border-slate-800 hover:border-slate-700 transition-all"
                                        >
                                          <div className="flex items-start sm:items-center gap-2 min-w-0 pr-2">
                                            <BookOpen className="w-3.5 h-3.5 text-indigo-400 shrink-0 mt-0.5 sm:mt-0" />
                                            <div className="min-w-0">
                                              <span
                                                className="text-slate-200 font-medium block truncate text-xs"
                                                title={src.title}
                                              >
                                                {src.title}
                                              </span>
                                              <div className="flex items-center gap-1.5 mt-0.5 flex-wrap">
                                                <span
                                                  className={`text-[10px] font-semibold px-1.5 py-0.2 rounded border ${getPlatformBadgeClass(
                                                    src.platform
                                                  )}`}
                                                >
                                                  {src.platform}
                                                </span>
                                                {src.type && (
                                                  <span className="text-[10px] text-slate-400 bg-slate-800 px-1.5 py-0.2 rounded border border-slate-700/50">
                                                    {src.type}
                                                  </span>
                                                )}
                                              </div>
                                            </div>
                                          </div>
                                          <a
                                            href={src.url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="inline-flex items-center justify-center gap-1 text-[11px] font-semibold px-2.5 py-1 bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-300 border border-indigo-500/30 hover:border-indigo-500/50 rounded-lg transition-all self-end sm:self-auto shrink-0 shadow-sm"
                                          >
                                            <span>Learn</span>
                                            <ExternalLink className="w-3 h-3" />
                                          </a>
                                        </div>
                                      ))}
                                    </div>
                                  ) : (
                                    <p className="text-[11px] text-slate-500 italic py-1 px-1">
                                      No verified external learning resources currently cataloged for this skill.
                                    </p>
                                  )}
                                </div>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* OPERATIONAL COMPETENCIES ACCORDION LIST */}
                  {filteredOpRec.length > 0 && (
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-amber-300 font-bold text-xs">
                        <span className="flex items-center gap-1.5">
                          <ShieldCheck className="w-3.5 h-3.5 text-amber-400" />
                          <span>Operational Skills ({filteredOpRec.length})</span>
                        </span>
                        <span className="text-[10px] bg-amber-500/10 text-amber-300 px-1.5 py-0.2 rounded font-mono border border-amber-500/20">
                          Workplace Tools
                        </span>
                      </div>

                      <div className="space-y-2">
                        {filteredOpRec.map((item) => {
                          const sources = item.learning_sources || [];
                          const isExpanded =
                            Boolean(resourceSearchQuery.trim()) || expandedSkills.has(item.skill);

                          return (
                            <div
                              key={item.skill}
                              className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden transition-all duration-200"
                            >
                              {/* ACCORDION ROW HEADER */}
                              <button
                                type="button"
                                onClick={() => toggleSkillExpand(item.skill)}
                                aria-expanded={isExpanded}
                                className="w-full px-3.5 py-2.5 flex items-center justify-between gap-2.5 text-left hover:bg-slate-800/50 transition-colors cursor-pointer"
                              >
                                <div className="flex items-center gap-2 min-w-0">
                                  <span className="w-2 h-2 rounded-full bg-amber-400 shrink-0" />
                                  <span className="text-xs font-bold text-slate-100 truncate">
                                    {item.skill}
                                  </span>
                                  <span className="text-[10px] bg-amber-500/10 text-amber-300 px-1.5 py-0.2 rounded font-semibold border border-amber-500/20 shrink-0">
                                    Operational
                                  </span>
                                </div>

                                <div className="flex items-center gap-2 shrink-0">
                                  <span
                                    className={`text-[10px] font-semibold px-2 py-0.5 rounded-md flex items-center gap-1 border ${
                                      sources.length > 0
                                        ? 'bg-slate-800 text-slate-300 border-slate-700/60'
                                        : 'bg-slate-900 text-slate-500 border border-slate-800'
                                    }`}
                                  >
                                    <BookOpen className="w-3 h-3 text-amber-400" />
                                    <span>
                                      {sources.length}{' '}
                                      {sources.length === 1 ? 'Resource' : 'Resources'}
                                    </span>
                                  </span>
                                  <ChevronDown
                                    className={`w-3.5 h-3.5 text-slate-400 transition-transform duration-200 ${
                                      isExpanded ? 'rotate-180' : ''
                                    }`}
                                  />
                                </div>
                              </button>

                              {/* ACCORDION ROW BODY */}
                              {isExpanded && (
                                <div className="p-3 bg-slate-950/70 border-t border-slate-800/80 space-y-2">
                                  {sources.length > 0 ? (
                                    <div className="space-y-1.5">
                                      {sources.map((src) => (
                                        <div
                                          key={src.url}
                                          className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs bg-slate-900/90 p-2.5 rounded-lg border border-slate-800 hover:border-slate-700 transition-all"
                                        >
                                          <div className="flex items-start sm:items-center gap-2 min-w-0 pr-2">
                                            <BookOpen className="w-3.5 h-3.5 text-amber-400 shrink-0 mt-0.5 sm:mt-0" />
                                            <div className="min-w-0">
                                              <span
                                                className="text-slate-200 font-medium block truncate text-xs"
                                                title={src.title}
                                              >
                                                {src.title}
                                              </span>
                                              <div className="flex items-center gap-1.5 mt-0.5 flex-wrap">
                                                <span
                                                  className={`text-[10px] font-semibold px-1.5 py-0.2 rounded border ${getPlatformBadgeClass(
                                                    src.platform
                                                  )}`}
                                                >
                                                  {src.platform}
                                                </span>
                                                {src.type && (
                                                  <span className="text-[10px] text-slate-400 bg-slate-800 px-1.5 py-0.2 rounded border border-slate-700/50">
                                                    {src.type}
                                                  </span>
                                                )}
                                              </div>
                                            </div>
                                          </div>
                                          <a
                                            href={src.url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="inline-flex items-center justify-center gap-1 text-[11px] font-semibold px-2.5 py-1 bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 border border-amber-500/30 hover:border-amber-500/50 rounded-lg transition-all self-end sm:self-auto shrink-0 shadow-sm"
                                          >
                                            <span>Learn</span>
                                            <ExternalLink className="w-3 h-3" />
                                          </a>
                                        </div>
                                      ))}
                                    </div>
                                  ) : (
                                    <p className="text-[11px] text-slate-500 italic py-1 px-1">
                                      No verified external learning resources currently cataloged for this skill.
                                    </p>
                                  )}
                                </div>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* SOFT SKILLS RECOMMENDATIONS */}
                  {filteredSoftRec.length > 0 && (
                    <div className="p-3.5 bg-slate-900/80 rounded-xl border border-slate-800 space-y-2.5">
                      <div className="flex items-center justify-between text-emerald-300 font-bold text-xs pb-2 border-b border-slate-800">
                        <span className="flex items-center gap-1.5">
                          <Brain className="w-3.5 h-3.5 text-emerald-400" />
                          <span>Behavioral Competencies ({filteredSoftRec.length})</span>
                        </span>
                        <span className="text-[10px] bg-emerald-500/10 text-emerald-300 px-1.5 py-0.2 rounded font-mono border border-emerald-500/20">
                          Interview Awareness
                        </span>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                        {filteredSoftRec.map((item) => (
                          <div
                            key={item.skill}
                            className="p-2.5 bg-slate-950/80 rounded-lg border border-slate-800 flex items-center justify-between gap-2"
                          >
                            <span className="text-xs font-bold text-slate-100 flex items-center gap-1.5 truncate">
                              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 shrink-0" />
                              <span className="truncate">{item.skill}</span>
                            </span>
                            <span className="text-[10px] bg-emerald-500/10 text-emerald-300 px-1.5 py-0.2 rounded font-semibold border border-emerald-500/20 shrink-0">
                              Interpersonal
                            </span>
                          </div>
                        ))}
                      </div>

                      <p className="text-[11px] text-slate-500 italic pt-0.5">
                        Soft skills are provided for behavioral awareness and interview preparation. External learning links and portfolio projects are intentionally not assigned to soft skills.
                      </p>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* SECTION 3: COMPACT NAVIGATION & NEXT STEPS ACTIONS */}
          <div className="glass-card p-4 sm:p-5 rounded-2xl border border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-4 shadow-xl">
            <div className="space-y-1">
              <h4 className="text-sm font-bold text-slate-100 flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-indigo-400" />
                <span>Bridge Your Validated Gaps</span>
              </h4>
              <p className="text-xs text-slate-400 max-w-xl leading-relaxed">
                {(skillGapData.project_addressable_missing_skills || []).length > 0
                  ? `You have ${(skillGapData.project_addressable_missing_skills || []).length} technical competencies that can be bridged by building targeted portfolio projects.`
                  : 'All identified missing competencies are operational or behavioral. Test score adjustments in the What-If lab.'}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5 shrink-0">
              <button
                type="button"
                onClick={() =>
                  navigate(`/projects?internship_id=${selectedInternshipId}`, {
                    state: {
                      from: `/skill-gap?internship_id=${selectedInternshipId}`,
                      fromLabel: 'Skill Gap Report',
                      internshipId: selectedInternshipId
                    }
                  })
                }
                className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-xl shadow-md shadow-indigo-600/25 flex items-center gap-1.5 transition-all cursor-pointer"
              >
                <FolderGit2 className="w-3.5 h-3.5" />
                <span>Recommended Projects</span>
                <ArrowRight className="w-3 h-3" />
              </button>

              <button
                type="button"
                onClick={() =>
                  navigate(`/what-if?internship_id=${selectedInternshipId}`, {
                    state: {
                      from: `/skill-gap?internship_id=${selectedInternshipId}`,
                      fromLabel: 'Skill Gap Report',
                      internshipId: selectedInternshipId
                    }
                  })
                }
                className="px-4 py-2 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500 text-white text-xs font-bold rounded-xl shadow-md shadow-purple-600/20 flex items-center gap-1.5 transition-all cursor-pointer"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>What-If Simulator</span>
              </button>

              <button
                type="button"
                onClick={() =>
                  navigate(`/internships/${selectedInternshipId}`, {
                    state: {
                      from: `/skill-gap?internship_id=${selectedInternshipId}`,
                      fromLabel: 'Skill Gap Report'
                    }
                  })
                }
                className="px-3.5 py-2 bg-slate-900 hover:bg-slate-800 text-slate-300 hover:text-white text-xs font-semibold rounded-xl border border-slate-800 transition-colors cursor-pointer"
              >
                <span>Internship Details</span>
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default SkillGapPage;
