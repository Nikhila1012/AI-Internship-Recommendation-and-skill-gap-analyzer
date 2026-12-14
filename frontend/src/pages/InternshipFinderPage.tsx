import React, { useEffect, useState, useMemo } from 'react';
import { useNavigate, useSearchParams, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Search,
  Filter,
  Briefcase,
  MapPin,
  Building2,
  Clock,
  ArrowUpDown,
  ChevronRight
} from 'lucide-react';
import { getPaginatedInternships, getTaxonomy } from '../api/internships';
import { cleanSnippetText } from '../utils/descriptionUtils';
import { ApplicationStatusControl } from '../components/ApplicationStatusControl';
import { StatusBadge, DeadlineDisplayBadge } from '../utils/statusUtils';
import type { Internship } from '../types';

export const InternshipFinderPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const initialSource = searchParams.get('source') || 'All';

  const [internships, setInternships] = useState<Internship[]>([]);
  const [taxonomyDomains, setTaxonomyDomains] = useState<string[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Load dynamic taxonomy on mount
  useEffect(() => {
    async function loadTaxonomy() {
      try {
        const tax = await getTaxonomy();
        if (tax && Array.isArray(tax.domains)) {
          const domNames = tax.domains.map((d: any) => d.name).filter(Boolean);
          setTaxonomyDomains(domNames);
        }
      } catch (err) {
        console.warn('Taxonomy load fallback:', err);
      }
    }
    loadTaxonomy();
  }, []);

  // Pagination & Count States
  const [page, setPage] = useState<number>(1);
  const limit = 20;
  const [total, setTotal] = useState<number>(0);
  const [totalPages, setTotalPages] = useState<number>(1);

  // Filter & Search States
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedDomain, setSelectedDomain] = useState('All');
  const [selectedLocation, setSelectedLocation] = useState('All');
  const [selectedSourceType, setSelectedSourceType] = useState(initialSource);
  const [sortBy, setSortBy] = useState<'title' | 'company' | 'skills'>('title');

  // Reset page to 1 when filters change
  const handleDomainChange = (val: string) => {
    setSelectedDomain(val);
    setPage(1);
  };
  const handleLocationChange = (val: string) => {
    setSelectedLocation(val);
    setPage(1);
  };
  const handleSourceChange = (val: string) => {
    setSelectedSourceType(val);
    setPage(1);
  };
  const handleSearchChange = (val: string) => {
    setSearchTerm(val);
    setPage(1);
  };

  useEffect(() => {
    let isMounted = true;
    async function loadData() {
      setLoading(true);
      setError(null);
      try {
        const res = await getPaginatedInternships({
          search: searchTerm ? searchTerm.trim() : undefined,
          domain: selectedDomain !== 'All' ? selectedDomain : undefined,
          location: selectedLocation !== 'All' ? selectedLocation : undefined,
          source_type: selectedSourceType !== 'All' ? selectedSourceType : undefined,
          active_only: true,
          page,
          limit
        });

        if (!isMounted) return;

        if (Array.isArray(res)) {
          setInternships(res);
          setTotal(res.length);
          setTotalPages(1);
        } else {
          setInternships(res.items || []);
          setTotal(res.total || 0);
          setTotalPages(res.pages || 1);
        }
      } catch (err: any) {
        if (isMounted) {
          setError(err.message || 'Failed to load internships');
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    }
    loadData();

    return () => {
      isMounted = false;
    };
  }, [searchTerm, selectedDomain, selectedLocation, selectedSourceType, page]);

  // Unique domain and location options from Taxonomy + fetched items
  const defaultDomains = ['All', 'Computer Science & IT', 'Electronics & Electrical Engineering', 'Mechanical Engineering', 'Civil Engineering & Architecture', 'Biotechnology & Life Sciences', 'Healthcare & Medical', 'Finance & Accounting', 'Marketing & Advertising', 'Business & Management', 'Other / Emerging'];
  const domains = useMemo(() => {
    const fetched = Array.from(new Set(internships.map((i) => i.domain).filter(Boolean)));
    const combined = ['All', ...taxonomyDomains, ...fetched, ...defaultDomains];
    return Array.from(new Set(combined));
  }, [internships, taxonomyDomains]);

  const defaultLocations = ['All', 'Remote', 'Bengaluru', 'Hyderabad', 'Mumbai', 'Delhi', 'Gurugram', 'Pune', 'Worldwide'];
  const locations = useMemo(() => {
    const fetched = Array.from(new Set(internships.map((i) => i.location).filter(Boolean)));
    return Array.from(new Set([...defaultLocations, ...fetched]));
  }, [internships]);

  const defaultSources = ['All', 'Adzuna', 'Unstop'];
  const sourceOptions = useMemo(() => {
    const fetched = internships.map((i) => {
      const name = i.source?.name?.toUpperCase() || '';
      if (name.includes('UNSTOP')) return 'Unstop';
      if (name.includes('ADZUNA')) return 'Adzuna';
      return null;
    }).filter(Boolean) as string[];
    return Array.from(new Set([...defaultSources, ...fetched]));
  }, [internships]);

  // Sorted internships for display
  const sortedInternships = useMemo(() => {
    return [...internships].sort((a, b) => {
      if (sortBy === 'company') return a.company.localeCompare(b.company);
      if (sortBy === 'skills') return (b.required_skills?.length || 0) - (a.required_skills?.length || 0);
      return a.title.localeCompare(b.title);
    });
  }, [internships, sortBy]);

  const getSourceBadgeClass = (sourceName?: string) => {
    const s = (sourceName || '').toUpperCase();
    if (s.includes('UNSTOP')) return 'bg-amber-500/10 text-amber-300 border-amber-500/20';
    if (s.includes('ADZUNA')) return 'bg-cyan-500/10 text-cyan-300 border-cyan-500/20';
    return 'bg-indigo-500/10 text-indigo-300 border-indigo-500/20';
  };

  const formatSourceBadgeName = (sourceName?: string) => {
    const s = (sourceName || '').toUpperCase();
    if (s.includes('UNSTOP')) return 'UNSTOP';
    if (s.includes('ADZUNA')) return 'ADZUNA';
    return sourceName || 'API';
  };

  return (
    <div className="space-y-6 pb-12">
      {/* HEADER TITLE */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold font-heading text-white tracking-tight">
            Explore Automated Internship Catalog
          </h1>
          <p className="text-sm text-slate-400">
            Browse live opportunities aggregated from Adzuna and Unstop feeds.
          </p>
        </div>
        <div className="text-xs text-slate-400 bg-slate-900 border border-slate-800 px-3.5 py-2 rounded-xl flex items-center gap-2">
          <span>Page <strong className="text-indigo-400">{page}</strong> of <strong className="text-slate-200">{totalPages}</strong></span>
          <span className="text-slate-600">•</span>
          <span>Showing <strong className="text-emerald-400">{internships.length}</strong> of <strong className="text-slate-200">{total}</strong> total opportunities</span>
        </div>
      </div>

      {/* SEARCH AND FILTER BAR */}
      <div className="glass-card p-4 rounded-2xl border border-slate-800 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {/* SEARCH INPUT */}
          <div className="relative lg:col-span-2">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => handleSearchChange(e.target.value)}
              placeholder="Search title, company, skill (e.g. Python, Baggage)..."
              className="w-full pl-10 pr-4 py-2.5 bg-slate-950/80 border border-slate-800 rounded-xl text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500"
            />
          </div>

          {/* DOMAIN FILTER */}
          <div>
            <select
              value={selectedDomain}
              onChange={(e) => handleDomainChange(e.target.value)}
              className="w-full px-3 py-2.5 bg-slate-950/80 border border-slate-800 rounded-xl text-sm text-slate-300 focus:outline-none focus:border-indigo-500"
            >
              <option value="All">All Domains</option>
              {domains.filter((d) => d !== 'All').map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>

          {/* LOCATION FILTER */}
          <div>
            <select
              value={selectedLocation}
              onChange={(e) => handleLocationChange(e.target.value)}
              className="w-full px-3 py-2.5 bg-slate-950/80 border border-slate-800 rounded-xl text-sm text-slate-300 focus:outline-none focus:border-indigo-500"
            >
              <option value="All">All Locations</option>
              {locations.filter((l) => l !== 'All').map((l) => (
                <option key={l} value={l}>{l}</option>
              ))}
            </select>
          </div>

          {/* SOURCE TYPE FILTER */}
          <div>
            <select
              value={selectedSourceType}
              onChange={(e) => handleSourceChange(e.target.value)}
              className="w-full px-3 py-2.5 bg-slate-950/80 border border-slate-800 rounded-xl text-sm text-slate-300 focus:outline-none focus:border-indigo-500"
            >
              <option value="All">All Sources</option>
              {sourceOptions.filter((s) => s !== 'All').map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
        </div>

        {/* SORT BY BAR */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between text-xs text-slate-400 pt-2 border-t border-slate-800/60 gap-2">
          <div className="flex items-center gap-2">
            <Filter className="w-3.5 h-3.5 text-indigo-400" />
            <span>Active Filters: Domain ({selectedDomain}), Location ({selectedLocation}), Source ({selectedSourceType})</span>
          </div>
          <div className="flex items-center gap-2">
            <ArrowUpDown className="w-3.5 h-3.5 text-slate-500" />
            <span>Sort by:</span>
            <button
              onClick={() => setSortBy('title')}
              className={`px-2 py-0.5 rounded ${sortBy === 'title' ? 'bg-indigo-600 text-white font-medium' : 'hover:text-slate-200'}`}
            >
              Title
            </button>
            <button
              onClick={() => setSortBy('company')}
              className={`px-2 py-0.5 rounded ${sortBy === 'company' ? 'bg-indigo-600 text-white font-medium' : 'hover:text-slate-200'}`}
            >
              Company
            </button>
            <button
              onClick={() => setSortBy('skills')}
              className={`px-2 py-0.5 rounded ${sortBy === 'skills' ? 'bg-indigo-600 text-white font-medium' : 'hover:text-slate-200'}`}
            >
              Skills Count
            </button>
          </div>
        </div>
      </div>

      {/* INTERNSHIPS GRID */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 animate-pulse">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="h-64 bg-slate-900/60 rounded-2xl border border-slate-800" />
          ))}
        </div>
      ) : error ? (
        <div className="glass-card p-8 rounded-2xl text-center text-rose-300 border border-rose-500/20">
          {error}
        </div>
      ) : sortedInternships.length === 0 ? (
        <div className="glass-card p-12 rounded-2xl text-center text-slate-400 border border-slate-800 space-y-3">
          <Briefcase className="w-10 h-10 text-slate-600 mx-auto" />
          <h3 className="text-base font-semibold text-slate-200">No internships matched your search criteria</h3>
          <p className="text-xs text-slate-500">Try clearing filters or changing search keywords.</p>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {sortedInternships.map((item) => (
              <motion.div
                key={item._id}
                whileHover={{ y: -3 }}
                className="glass-card glass-card-hover p-6 rounded-2xl border border-slate-800 flex flex-col justify-between relative focus-within:z-30 hover:z-20"
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-md bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">
                      {item.domain}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <StatusBadge item={item} />
                      <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-md border ${getSourceBadgeClass(item.source?.name)}`}>
                        {formatSourceBadgeName(item.source?.name)}
                      </span>
                    </div>
                  </div>

                  <div>
                    <h3 className="text-lg font-bold text-slate-100 line-clamp-1">
                      {item.display_role_title || item.title}
                    </h3>
                    <div className="flex items-center gap-3 text-xs text-slate-400 mt-1">
                      <span className="flex items-center gap-1 font-medium text-slate-300">
                        <Building2 className="w-3.5 h-3.5 text-indigo-400" />
                        {item.company}
                      </span>
                      <span className="flex items-center gap-1">
                        <MapPin className="w-3.5 h-3.5 text-slate-500" />
                        {item.location}
                      </span>
                    </div>
                  </div>

                  <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed">
                    {cleanSnippetText(item.description)}
                  </p>

                  {/* SKILLS */}
                  <div>
                    <span className="text-[11px] font-semibold text-slate-400 block mb-1.5">
                      Required Skills ({item.required_skills?.length || 0}):
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {item.required_skills?.slice(0, 5).map((skill) => (
                        <span
                          key={skill}
                          className="px-2 py-0.5 text-[11px] font-medium bg-slate-800 text-slate-300 rounded-md border border-slate-700/60"
                        >
                          {skill}
                        </span>
                      ))}
                      {(item.required_skills?.length || 0) > 5 && (
                        <span className="px-2 py-0.5 text-[11px] font-medium bg-slate-900 text-slate-400 rounded-md border border-slate-800">
                          +{(item.required_skills?.length || 0) - 5} more
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {/* FOOTER INFO & ACTION */}
                <div className="pt-4 mt-4 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="flex items-center gap-2">
                    <ApplicationStatusControl
                      internshipId={item._id || ''}
                      internshipTitle={item.title}
                      size="sm"
                    />
                    <div className="hidden sm:flex items-center gap-1.5 text-slate-400 text-[11px] ml-1">
                      <Clock className="w-3.5 h-3.5 text-slate-500" />
                      <span>{item.duration || 'Flexible'}</span>
                    </div>
                    <DeadlineDisplayBadge
                      deadline={item.deadline}
                      deadlineDisplay={item.deadline_display}
                      isExpired={item.is_active === false || item.application_status === 'expired'}
                    />
                  </div>
                  <button
                    onClick={() =>
                      navigate(`/internships/${item._id}`, {
                        state: {
                          from: location.pathname + location.search,
                          fromLabel: 'Internship Finder'
                        }
                      })
                    }
                    className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white font-medium rounded-xl transition-all shadow-md shadow-indigo-600/20 flex items-center gap-1 cursor-pointer"
                  >
                    <span>View Details</span>
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </motion.div>
            ))}
          </div>

          {/* PAGINATION NAVIGATION BAR */}
          {totalPages > 1 && (
            <div className="glass-card p-4 rounded-2xl border border-slate-800 flex items-center justify-between">
              <div className="text-xs text-slate-400 font-medium">
                Page <strong className="text-indigo-400">{page}</strong> of <strong className="text-slate-200">{totalPages}</strong> ({total} Total Opportunities)
              </div>
              <div className="flex items-center gap-2">
                <button
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="px-3.5 py-1.5 bg-slate-900 hover:bg-slate-800 disabled:opacity-40 border border-slate-800 rounded-xl text-xs font-semibold text-slate-300 transition-colors"
                >
                  Previous
                </button>
                <div className="flex items-center gap-1 px-2">
                  {Array.from({ length: Math.min(5, totalPages) }, (_, idx) => {
                    let pageNum = page;
                    if (totalPages <= 5) pageNum = idx + 1;
                    else if (page <= 3) pageNum = idx + 1;
                    else if (page >= totalPages - 2) pageNum = totalPages - 4 + idx;
                    else pageNum = page - 2 + idx;

                    return (
                      <button
                        key={pageNum}
                        onClick={() => setPage(pageNum)}
                        className={`w-7 h-7 rounded-lg text-xs font-bold transition-colors ${
                          page === pageNum
                            ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/30'
                            : 'bg-slate-900 hover:bg-slate-800 text-slate-400 border border-slate-800'
                        }`}
                      >
                        {pageNum}
                      </button>
                    );
                  })}
                </div>
                <button
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  className="px-3.5 py-1.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 rounded-xl text-xs font-semibold text-white shadow-md shadow-indigo-600/20 transition-all"
                >
                  Next Page
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
