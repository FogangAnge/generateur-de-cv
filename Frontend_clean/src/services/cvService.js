import apiClient from './apiClient';

// Service pour les CV (CRUD, export PDF).

const DEFAULT_SECTIONS = [
  { key: 'profile', label: 'PROFIL PROFESSIONNEL' },
  { key: 'education', label: 'FORMATION' },
  { key: 'skills', label: 'COMPÉTENCES' },
  { key: 'tools', label: 'OUTILS INFORMATIQUES' },
  { key: 'languages', label: 'LANGUES' },
  { key: 'interests', label: "CENTRES D'INTÉRÊT" },
  { key: 'experience', label: 'EXPÉRIENCES PROFESSIONNELLES' },
];

const SECTION_LABELS = Object.fromEntries(DEFAULT_SECTIONS.map((s) => [s.key, s.label]));

// Mapping UI <-> backend.
// Backend: `cv.template` attend un ID numérique de Template.
// Frontend: l'UI utilise des clés (modern/classic/creative-premium).
//
// Aujourd'hui, on seed par défaut:
// - 1 => Minimal Free (style: minimal) -> on l'affiche comme "modern"
// - 2 => Modern Premium (style: modern) -> on l'affiche comme "creative-premium"
function templateKeyToTemplateId(templateKey) {
  const raw = templateKey ?? '';
  const key = String(raw).toLowerCase();

  const maybeId = Number(templateKey);
  if (Number.isFinite(maybeId) && maybeId > 0) return maybeId;

  if (key.includes('premium')) return 2;
  if (key === 'classic' || key === 'modern') return 1;
  return 1; // fallback: template free
}

function templateIdToTemplateKey(templateId) {
  // L'UI s'appuie désormais sur l'ID numérique du template (renvoyé par le backend).
  const id = Number(templateId);
  if (Number.isFinite(id) && id > 0) return id;
  return 1;
}

function fromBackendCV(cv) {
  if (!cv) return null;

  const orderKeys = Array.isArray(cv.sections_order) ? cv.sections_order : null;
  const sections = orderKeys?.length
    ? orderKeys.map((k) => ({ key: k, label: SECTION_LABELS[k] || k }))
    : DEFAULT_SECTIONS;

  const allowedKeys = new Set(DEFAULT_SECTIONS.map((s) => s.key));
  const filtered = (sections || []).filter((s) => allowedKeys.has(s.key));
  const existingKeys = new Set(filtered.map((s) => s.key));
  const mergedSections = [
    ...filtered,
    ...DEFAULT_SECTIONS.filter((s) => !existingKeys.has(s.key)),
  ];

  const toolsText = (cv.tools || [])
    .map((t) => (t.level ? `${t.name} - ${t.level}` : t.name))
    .join(', ');
  const languagesText = (cv.languages || [])
    .map((l) => (l.level ? `${l.name} - ${l.level}` : l.name))
    .join(', ');
  const interestsText = (cv.interests || []).map((i) => i.name).join(', ');

  return {
    ...cv,
    templateKey: templateIdToTemplateKey(cv.template),
    sections: mergedSections,
    data: {
      identity: {
        fullName: cv.full_name || '',
        title: cv.headline || cv.summary || ''
      },
      experience: {
        title: cv.experiences?.[0]?.role || '',
        summary: cv.experiences?.[0]?.description || ''
      },
      profile: {
        content: cv.summary || ''
      },
      skills: {
        items: (cv.skills || []).map((s) => s.name).join(', ')
      },
      education: {
        content: (cv.educations || []).map((e) => `${e.degree} - ${e.school}`).join('\n')
      },
      projects: {
        content: (cv.projects || []).map((p) => p.name).join('\n')
      },
      tools: {
        items: toolsText
      },
      languages: {
        items: languagesText
      },
      interests: {
        items: interestsText
      }
    },
    photoUrl: cv.photo || null
  };
}

function parseCommaList(content) {
  return String(content || '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
}

function parseNameLevelList(content) {
  // Support: "Nom - Niveau, Nom2 - Niveau2" (ou juste "Nom")
  return parseCommaList(content).map((item, idx) => {
    const parts = item.split('-').map((p) => p.trim()).filter(Boolean);
    if (parts.length >= 2) {
      return { order: idx, name: parts.slice(0, -1).join(' - '), level: parts[parts.length - 1] };
    }
    return { order: idx, name: item, level: '' };
  });
}

function toBackendCV(payload) {
  const title = payload?.title || 'CV sans titre';
  const full_name = payload?.data?.identity?.fullName || payload?.full_name || '';
  const headline = payload?.data?.identity?.title || payload?.headline || payload?.summary || '';
  const template = templateKeyToTemplateId(payload?.template || payload?.templateKey || 1);

  // sections order (front -> backend)
  const sectionOrder = Array.isArray(payload?.sections)
    ? payload.sections.map((s) => (typeof s === 'string' ? s : s?.key)).filter(Boolean)
    : (Array.isArray(payload?.sections_order) ? payload.sections_order : undefined);

  const profileContent = payload?.data?.profile?.content || payload?.summary || '';

  const experienceTitle = payload?.data?.experience?.title || '';
  const experienceSummary = payload?.data?.experience?.summary || '';
  const skills = parseCommaList(payload?.data?.skills?.items || '').map((name, idx) => ({
    order: idx,
    name,
    level: ''
  }));

  const educationContent = payload?.data?.education?.content || '';
  const educations = String(educationContent)
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    .slice(0, 20)
    .map((line, idx) => {
      const parts = line.split('-').map((p) => p.trim()).filter(Boolean);
      if (parts.length >= 2) {
        return { order: idx, degree: parts[0] || '', school: parts.slice(1).join(' - '), field_of_study: '', start_date: '', end_date: '', description: '' };
      }
      return { order: idx, degree: '', school: line, field_of_study: '', start_date: '', end_date: '', description: '' };
    });

  const tools = parseNameLevelList(payload?.data?.tools?.items || '').map((t) => ({
    order: t.order,
    name: t.name,
    level: t.level || ''
  }));

  const languages = parseNameLevelList(payload?.data?.languages?.items || '').map((l) => ({
    order: l.order,
    name: l.name,
    level: l.level || ''
  }));

  const interests = parseCommaList(payload?.data?.interests?.items || '').map((name, idx) => ({
    order: idx,
    name
  }));

  const projectsContent = payload?.data?.projects?.content || '';
  const projects = String(projectsContent)
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    .slice(0, 20)
    .map((line, idx) => {
      // Support: "Nom https://..." or "Nom - Description" (link optional)
      const urlMatch = line.match(/https?:\/\/\S+/);
      if (urlMatch) {
        const url = urlMatch[0];
        const name = line.replace(url, '').replace(/[-|]/g, ' ').trim();
        return { order: idx, name: name || 'Projet', description: '', link: url };
      }
      const dashParts = line.split('-').map((p) => p.trim());
      if (dashParts.length >= 2) {
        return { order: idx, name: dashParts[0] || 'Projet', description: dashParts.slice(1).join('-'), link: '' };
      }
      return { order: idx, name: line, description: '', link: '' };
    });

  return {
    title,
    summary: profileContent || '',
    full_name,
    headline,
    template,
    is_default: Boolean(payload?.is_default),
    experiences: experienceTitle || experienceSummary
      ? [
          {
            order: 0,
            company: 'N/A',
            role: experienceTitle || 'Expérience',
            location: '',
            start_date: '',
            end_date: '',
            description: experienceSummary
          }
        ]
      : [],
    skills,
    educations,
    projects,
    tools,
    languages,
    interests,
    sections_order: sectionOrder || undefined
  };
}

export async function listCVs() {
  const { data } = await apiClient.get('/cv/cvs/');
  return (data || []).map(fromBackendCV);
}

export async function listCVTemplates() {
  // Auth requis côté backend.
  const { data } = await apiClient.get('/cv/templates/');
  return data || [];
}

export async function getCV(id) {
  const { data } = await apiClient.get(`/cv/cvs/${id}/`);
  return fromBackendCV(data);
}

export async function createCV(payload) {
  const { data } = await apiClient.post('/cv/cvs/', toBackendCV(payload));
  return fromBackendCV(data);
}

export async function updateCV(id, payload) {
  const { data } = await apiClient.patch(`/cv/cvs/${id}/`, toBackendCV(payload));
  return fromBackendCV(data);
}

export async function deleteCV(id) {
  await apiClient.delete(`/cv/cvs/${id}/`);
}

export async function exportCVToPdf(id) {
  // Deux options possibles :
  // 1) Le backend génère le PDF (recommandé SaaS) => renvoie une URL de téléchargement
  // 2) Le frontend génère un HTML/CSS spécifique, le backend le convertit en PDF.
  const { data } = await apiClient.post(`/cv/cvs/${id}/export/pdf/`, {}, { responseType: 'blob' });
  return data;
}

export async function uploadCVPhoto(id, file) {
  const formData = new FormData();
  formData.append('photo', file);
  const { data } = await apiClient.post(`/cv/cvs/${id}/photo/`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
  return fromBackendCV(data);
}

