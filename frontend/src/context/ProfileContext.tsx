import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import type { StudentProfile } from '../types';
import { getMyProfile, getStudentProfile } from '../api/students';
import { useAuth } from './AuthContext';

interface ProfileContextType {
  activeProfileId: string;
  setActiveProfileId: (id: string) => void;
  activeProfile: StudentProfile | null;
  loading: boolean;
  error: string | null;
  refreshProfile: () => Promise<void>;
}

const ProfileContext = createContext<ProfileContextType | undefined>(undefined);

export const ProfileProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, isAuthenticated, updateProfileCompletedState } = useAuth();
  const [activeProfileId, setActiveProfileId] = useState<string>('');
  const [activeProfile, setActiveProfile] = useState<StudentProfile | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const userKey = user ? (user.id || user.email || '') : '';
  const profileId = user?.profile_id || '';

  const fetchProfile = useCallback(async () => {
    if (!isAuthenticated) {
      setActiveProfile(null);
      setActiveProfileId('');
      setLoading(false);
      return;
    }

    setLoading(true);
    setError(null);

    try {
      // First try fetching authenticated user's profile (/me)
      const data = await getMyProfile();
      setActiveProfile(data);
      if (data._id) {
        setActiveProfileId(data._id);
      }
      if (data.profile_completed !== undefined) {
        updateProfileCompletedState(data.profile_completed);
      }
    } catch (err: any) {
      console.warn('Could not load authenticated profile:', err.message);
      // Fallback: if profileId exists, try loading by ID
      if (profileId) {
        try {
          const fallbackData = await getStudentProfile(profileId);
          setActiveProfile(fallbackData);
          setActiveProfileId(profileId);
        } catch {
          setError(err.message || 'Failed to fetch student profile');
        }
      } else {
        setError(err.message || 'Failed to fetch student profile');
      }
    } finally {
      setLoading(false);
    }
  }, [isAuthenticated, userKey, profileId, updateProfileCompletedState]);

  useEffect(() => {
    fetchProfile();
  }, [fetchProfile]);

  const refreshProfile = async () => {
    await fetchProfile();
  };

  return (
    <ProfileContext.Provider
      value={{
        activeProfileId,
        setActiveProfileId,
        activeProfile,
        loading,
        error,
        refreshProfile,
      }}
    >
      {children}
    </ProfileContext.Provider>
  );
};

export const useProfile = (): ProfileContextType => {
  const context = useContext(ProfileContext);
  if (!context) {
    throw new Error('useProfile must be used within a ProfileProvider');
  }
  return context;
};
