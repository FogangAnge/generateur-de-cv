import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { motion, Reorder } from 'framer-motion';
import * as cvService from '../../services/cvService';
import { useCV } from '../../context/CVContext';
import { useUI } from '../../context/UIContext';
import { BrandMark } from '../../components/brand/BrandMark';

// Page d’édition de CV avec formulaire par sections + drag & drop + preview live.

const SECTION_TYPES = [
  { key: 'profile', label: 'PROFIL PROFESSIONNEL' },
  { key: 'education', label: 'FORMATION' },
  { key: 'skills', label: 'COMPÉTENCES' },
  { key: 'tools', label: 'OUTILS INFORMATIQUES' },
  { key: 'languages', label: 'LANGUES' },
  { key: 'interests', label: "CENTRES D'INTÉRÊT" },
  { key: 'experience', label: 'EXPÉRIENCES PROFESSIONNELLES' }
];

export default function CVEditorPage() {
  const { id } = useParams();
  const { currentCV, setCurrentCV, updateSectionOrder } = useCV();
  const { addToast } = useUI();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [sectionsOrder, setSectionsOrder] = useState([]);
  const [photoFile, setPhotoFile] = useState(null);
  const [cvTemplates, setCvTemplates] = useState([]);

  useEffect(() => {
    const load = async () => {
      try {
        const [cv, templates] = await Promise.all([
          cvService.getCV(id),
          cvService.listCVTemplates().catch(() => [])
        ]);
        setCurrentCV(cv);
        setSectionsOrder(cv.sections || []);
        setCvTemplates(templates || []);
      } catch (e) {
        addToast({ title: 'CV introuvable', message: 'Retournez au dashboard et réessayez.' });
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [id, setCurrentCV, addToast]);

  const handleSave = async () => {
    if (!currentCV) return;
    setSaving(true);
    try {
      const updated = await cvService.updateCV(currentCV.id, {
        ...currentCV,
        sections: sectionsOrder
      });
      setCurrentCV(updated);
      updateSectionOrder(updated.sections);
      addToast({ title: 'Sauvegardé', message: 'Vos modifications ont été enregistrées.' });
    } catch (e) {
      addToast({ title: 'Erreur de sauvegarde', message: 'Réessayez dans quelques instants.' });
    } finally {
      setSaving(false);
    }
  };

  const handleUploadPhoto = async () => {
    if (!currentCV || !photoFile) return;
    try {
      const updated = await cvService.uploadCVPhoto(currentCV.id, photoFile);
      setCurrentCV(updated);
      setSectionsOrder(updated.sections || sectionsOrder);
      updateSectionOrder(updated.sections);
      addToast({ title: 'Photo mise à jour', message: 'La photo a été enregistrée.' });
      setPhotoFile(null);
    } catch (e) {
      addToast({ title: 'Erreur photo', message: 'Impossible d’importer la photo.' });
    }
  };

  const handleExportPdf = async () => {
    if (!currentCV) return;
    try {
      const blob = await cvService.exportCVToPdf(currentCV.id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'profolio-cv.pdf';
      a.click();
      window.URL.revokeObjectURL(url);
      addToast({ title: 'Export PDF', message: 'Téléchargement lancé.' });
    } catch (e) {
      addToast({ title: 'Export impossible', message: 'Réessayez plus tard.' });
    }
  };

  const handleTemplateChange = (templateKey) => {
    if (!currentCV) return;
    setCurrentCV({ ...currentCV, templateKey });
  };

  const handleFieldChange = (sectionKey, field, value) => {
    setCurrentCV((prev) => ({
      ...prev,
      data: {
        ...(prev?.data || {}),
        [sectionKey]: {
          ...(prev?.data?.[sectionKey] || {}),
          [field]: value
        }
      }
    }));
  };

  const parseEducationLines = (content) => {
    return String(content || '')
      .split('\n')
      .map((l) => l.trim())
      .filter(Boolean)
      .slice(0, 20)
      .map((line) => {
        const parts = line.split('-').map((p) => p.trim()).filter(Boolean);
        if (parts.length >= 2) {
          return `${parts[0] || ''} - ${parts.slice(1).join(' - ')}`.trim();
        }
        return line;
      });
  };

  const parseProjectLines = (content) => {
    return String(content || '')
      .split('\n')
      .map((l) => l.trim())
      .filter(Boolean)
      .slice(0, 20)
      .map((line) => {
        const urlMatch = line.match(/https?:\/\/\S+/);
        if (urlMatch) {
          const url = urlMatch[0];
          const name = line.replace(url, '').replace(/[-|]/g, ' ').trim();
          return { name: name || 'Projet', link: url, description: '' };
        }
        const dashParts = line.split('-').map((p) => p.trim());
        if (dashParts.length >= 2) {
          return { name: dashParts[0] || 'Projet', link: '', description: dashParts.slice(1).join('-') };
        }
        return { name: line, link: '', description: '' };
      });
  };

  if (loading || !currentCV) {
    return <div className="text-xs text-slate-400">Chargement de l’éditeur…</div>;
  }

  const selectedTemplateId = Number(currentCV.templateKey);
  const selectedTemplate = cvTemplates.find((t) => Number(t.id) === selectedTemplateId);

  return (
    <div className="grid lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)] gap-5 h-[calc(100vh-5.5rem)]">
      {/* Colonne gauche : formulaire + drag & drop */}
      <div className="glass-panel p-4 flex flex-col h-full">
        <div className="flex items-center justify-between mb-3 gap-3">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <BrandMark size="sm" />
              <div className="text-xs font-semibold text-slate-700">Éditeur CV</div>
            </div>
            <input
              type="text"
              value={currentCV.title || ''}
              onChange={(e) => setCurrentCV({ ...currentCV, title: e.target.value })}
                className="bg-transparent text-sm font-medium border-b border-slate-200 focus:outline-none focus:border-profolio-tealDark w-full"
            />
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mt-3">
              <input
                type="text"
                placeholder="Nom complet"
                value={currentCV.data?.identity?.fullName || ''}
                onChange={(e) =>
                  setCurrentCV((prev) => ({
                    ...prev,
                    data: {
                      ...(prev?.data || {}),
                      identity: { ...(prev?.data?.identity || {}), fullName: e.target.value }
                    }
                  }))
                }
                className="w-full bg-white/70 border border-slate-200 rounded-md px-3 py-1.5 text-[11px]"
              />
              <input
                type="text"
                placeholder="Titre professionnel"
                value={currentCV.data?.identity?.title || ''}
                onChange={(e) =>
                  setCurrentCV((prev) => ({
                    ...prev,
                    data: {
                      ...(prev?.data || {}),
                      identity: { ...(prev?.data?.identity || {}), title: e.target.value }
                    }
                  }))
                }
                className="w-full bg-white/70 border border-slate-200 rounded-md px-3 py-1.5 text-[11px]"
              />
            </div>
            <div className="text-[11px] text-slate-500 mt-1">
              Choisissez les sections, réordonnez-les et remplissez vos informations.
            </div>
          </div>
          <div className="flex flex-col sm:items-end gap-2">
            <button
              onClick={handleSave}
              disabled={saving}
              className="px-3 py-1.5 rounded-lg bg-profolio-green text-slate-950 text-xs font-medium hover:bg-profolio-greenDark disabled:opacity-60"
            >
              {saving ? 'Sauvegarde…' : 'Sauvegarder'}
            </button>
            <button
              type="button"
              onClick={handleExportPdf}
              className="px-3 py-1.5 rounded-lg bg-slate-100 text-slate-900 text-xs font-medium hover:bg-slate-200"
            >
              Télécharger PDF
            </button>
            <div className="flex items-center gap-2">
              <input
                type="file"
                accept="image/*"
                onChange={(e) => setPhotoFile(e.target.files?.[0] || null)}
                className="text-[10px]"
              />
              <button
                type="button"
                onClick={handleUploadPhoto}
                disabled={!photoFile}
                className="px-2 py-1 rounded-lg bg-profolio-tealLight/30 text-profolio-tealDark text-[11px] hover:bg-profolio-tealLight/50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Import photo
              </button>
            </div>
          </div>
        </div>

        <div className="mb-3">
          <label className="text-[11px] text-slate-400">Template</label>
          <div className="mt-1 flex gap-2 flex-wrap">
            {cvTemplates.length > 0 ? (
              cvTemplates.map((tpl) => {
                const isSelected = Number(currentCV.templateKey) === Number(tpl.id);
                const isLocked = tpl.tier === 'premium' && !tpl.has_access;

                return (
                  <button
                    key={tpl.id}
                    type="button"
                    disabled={isLocked}
                    onClick={() => handleTemplateChange(tpl.id)}
                    className={`px-3 py-1.5 rounded-full border text-[11px] ${
                      isSelected
                        ? 'border-profolio-tealDark bg-profolio-tealLight/20 text-profolio-tealDark'
                        : 'border-slate-200 text-slate-700 hover:border-slate-300'
                    } ${isLocked ? 'opacity-60 cursor-not-allowed' : ''}`}
                  >
                    {tpl.name || `Template ${tpl.id}`}
                    {isLocked ? ' 🔒' : ''}
                  </button>
                );
              })
            ) : (
              <div className="text-[11px] text-slate-500">Templates indisponibles…</div>
            )}
          </div>
          <p className="text-[10px] text-slate-500 mt-1">
            Les templates marqués 🔒 peuvent être réservés aux comptes premium (à gérer dans le backend & admin).
          </p>
        </div>

        <div className="flex-1 overflow-auto pr-1 scroll-thin">
          <Reorder.Group
            axis="y"
            values={sectionsOrder}
            onReorder={(newOrder) => {
              setSectionsOrder(newOrder);
            }}
            className="space-y-3"
          >
            {sectionsOrder.map((section) => (
              <Reorder.Item
                key={section.key}
                value={section}
                whileDrag={{ scale: 1.01, boxShadow: '0 18px 45px rgba(15, 23, 42, 0.45)' }}
                className="rounded-lg border border-slate-200 bg-white/60 p-3 cursor-grab active:cursor-grabbing"
              >
                <div className="flex items-center justify-between text-xs mb-2">
                  <span className="font-medium">{section.label}</span>
                  <span className="text-[10px] text-slate-500">Glissez pour réordonner</span>
                </div>
                {section.key === 'experience' && (
                  <div className="space-y-2">
                    <input
                      type="text"
                      placeholder="Dernier poste (ex: Senior Developer)"
                      value={currentCV.data?.experience?.title || ''}
                      onChange={(e) => handleFieldChange('experience', 'title', e.target.value)}
                      className="w-full bg-white/70 border border-slate-200 rounded-md px-3 py-1.5 text-[11px]"
                    />
                    <textarea
                      placeholder="Résumé de vos missions principales…"
                      rows={3}
                      value={currentCV.data?.experience?.summary || ''}
                      onChange={(e) => handleFieldChange('experience', 'summary', e.target.value)}
                      className="w-full bg-white/70 border border-slate-200 rounded-md px-3 py-1.5 text-[11px]"
                    />
                  </div>
                )}
                {section.key === 'profile' && (
                  <textarea
                    rows={4}
                    placeholder="Votre profil professionnel (3-6 lignes)"
                    value={currentCV.data?.profile?.content || ''}
                    onChange={(e) => handleFieldChange('profile', 'content', e.target.value)}
                    className="w-full bg-white/70 border border-slate-200 rounded-md px-3 py-1.5 text-[11px]"
                  />
                )}
                {section.key === 'skills' && (
                  <input
                    type="text"
                    placeholder="Compétences (séparées par des virgules)"
                    value={currentCV.data?.skills?.items || ''}
                    onChange={(e) => handleFieldChange('skills', 'items', e.target.value)}
                    className="w-full bg-white/70 border border-slate-200 rounded-md px-3 py-1.5 text-[11px]"
                  />
                )}
                {section.key === 'education' && (
                  <textarea
                    rows={2}
                    placeholder="Diplômes, écoles, années…"
                    value={currentCV.data?.education?.content || ''}
                    onChange={(e) => handleFieldChange('education', 'content', e.target.value)}
                    className="w-full bg-white/70 border border-slate-200 rounded-md px-3 py-1.5 text-[11px]"
                  />
                )}
                {section.key === 'tools' && (
                  <textarea
                    rows={2}
                    placeholder="Outils informatiques (séparés par des virgules, ex: React - Avancé)"
                    value={currentCV.data?.tools?.items || ''}
                    onChange={(e) => handleFieldChange('tools', 'items', e.target.value)}
                    className="w-full bg-white/70 border border-slate-200 rounded-md px-3 py-1.5 text-[11px]"
                  />
                )}
                {section.key === 'languages' && (
                  <textarea
                    rows={2}
                    placeholder="Langues (ex: Français - C1, Anglais - B2)"
                    value={currentCV.data?.languages?.items || ''}
                    onChange={(e) => handleFieldChange('languages', 'items', e.target.value)}
                    className="w-full bg-white/70 border border-slate-200 rounded-md px-3 py-1.5 text-[11px]"
                  />
                )}
                {section.key === 'interests' && (
                  <input
                    type="text"
                    placeholder="Centres d’intérêt (séparés par des virgules)"
                    value={currentCV.data?.interests?.items || ''}
                    onChange={(e) => handleFieldChange('interests', 'items', e.target.value)}
                    className="w-full bg-white/70 border border-slate-200 rounded-md px-3 py-1.5 text-[11px]"
                  />
                )}
                {section.key === 'projects' && (
                  <textarea
                    rows={3}
                    placeholder="Projets marquants, GitHub, produits livrés…"
                    value={currentCV.data?.projects?.content || ''}
                    onChange={(e) => handleFieldChange('projects', 'content', e.target.value)}
                    className="w-full bg-white/70 border border-slate-200 rounded-md px-3 py-1.5 text-[11px]"
                  />
                )}
              </Reorder.Item>
            ))}
          </Reorder.Group>
        </div>
      </div>

      {/* Colonne droite : preview live du CV */}
      <div className="glass-panel p-4 bg-gradient-to-b from-white to-profolio-tealLight/10 overflow-auto scroll-thin">
        <div className="flex items-center justify-between mb-3 text-xs text-slate-400">
          <span className="flex items-center gap-2">
            <BrandMark size="sm" />
            Prévisualisation live
          </span>
          <span>Template : {selectedTemplate?.name || currentCV.templateKey}</span>
        </div>
        <div className="bg-white/60 rounded-xl p-5 border border-slate-200 shadow-soft text-xs">
          <div className="grid grid-cols-[minmax(0,190px)_minmax(0,1fr)] gap-4">
            {/* Sidebar */}
            <div className="rounded-lg border border-slate-200/70 bg-white/40 p-3">
              <div className="relative">
                {currentCV.photoUrl && (
                  <div className="absolute -top-2 right-0">
                    <img
                      src={currentCV.photoUrl}
                      alt="Photo"
                      className="w-14 h-14 object-cover rounded-full border border-slate-200 bg-white/70"
                    />
                  </div>
                )}
                <h2 className="text-base font-semibold pt-1">
                  {currentCV.data?.identity?.fullName || 'Votre nom complet'}
                </h2>
                <div className="text-[11px] text-slate-500">
                  {currentCV.data?.identity?.title || 'Titre professionnel'}
                </div>
              </div>

              <div className="mt-3 space-y-3">
                <div className="text-[11px] font-semibold text-slate-700">PROFIL PROFESSIONNEL</div>
                <div className="text-[11px] text-slate-400 whitespace-pre-line">
                  {currentCV.data?.profile?.content || 'Décrivez votre profil professionnel (2 à 6 lignes).'}
                </div>

                <div className="text-[11px] font-semibold text-slate-700">FORMATION</div>
                <div className="text-[11px] text-slate-400 whitespace-pre-line">
                  {(currentCV.data?.education?.content &&
                    parseEducationLines(currentCV.data.education.content).length > 0)
                    ? parseEducationLines(currentCV.data.education.content).join('\n')
                    : 'Vos diplômes et formations apparaîtront ici.'}
                </div>

                <div className="text-[11px] font-semibold text-slate-700">COMPÉTENCES</div>
                <div className="flex flex-wrap gap-1.5">
                  {((currentCV.data?.skills?.items || '') || '').length > 0 ? (
                    currentCV.data.skills.items
                      .split(',')
                      .filter(Boolean)
                      .map((skill) => (
                        <span
                          key={skill}
                          className="px-2 py-0.5 rounded-full bg-profolio-green/10 text-profolio-green text-[10px]"
                        >
                          {skill.trim()}
                        </span>
                      ))
                  ) : (
                    <span className="text-slate-400">Ajoutez des compétences</span>
                  )}
                </div>

                <div className="text-[11px] font-semibold text-slate-700">OUTILS INFORMATIQUES</div>
                <div className="flex flex-wrap gap-1.5">
                  {(currentCV.data?.tools?.items || '')
                    .split(',')
                    .map((tool) => tool.trim())
                    .filter(Boolean)
                    .slice(0, 10)
                    .map((tool) => (
                      <span
                        key={tool}
                        className="px-2 py-0.5 rounded-full bg-amber-200/40 text-amber-900 text-[10px]"
                      >
                        {tool}
                      </span>
                    ))}
                </div>

                <div className="text-[11px] font-semibold text-slate-700">LANGUES</div>
                <div className="text-[11px] text-slate-400">
                  {(currentCV.data?.languages?.items || '').split(',').map((x) => x.trim()).filter(Boolean).join(' · ') || 'Ajoutez des langues'}
                </div>

                <div className="text-[11px] font-semibold text-slate-700">CENTRES D'INTÉRÊT</div>
                <div className="text-[11px] text-slate-400">
                  {(currentCV.data?.interests?.items || '').split(',').map((x) => x.trim()).filter(Boolean).join(' · ') || 'Ajoutez des centres d’intérêt'}
                </div>
              </div>
            </div>

            {/* Colonne droite */}
            <div>
              <div className="text-[11px] font-semibold text-slate-700 mb-2 border-b border-slate-200/80 pb-2">
                EXPÉRIENCES PROFESSIONNELLES
              </div>
              <div className="space-y-3">
                {(currentCV.experiences || []).length > 0 ? (
                  currentCV.experiences
                    .slice(0, 6)
                    .sort((a, b) => (a.order || 0) - (b.order || 0))
                    .map((exp, idx) => (
                      <div key={exp.id || idx} className="text-[11px] text-slate-400">
                        <div className="font-semibold text-slate-700 mb-0.5">
                          {exp.role || exp.company || 'Expérience'}
                        </div>
                        <div className="text-[10px] text-slate-500">
                          {(exp.company || '').trim() || ''}
                        </div>
                        {exp.start_date || exp.end_date ? (
                          <div className="text-[10px] text-slate-500">
                            {(exp.start_date || '')} {(exp.end_date ? `-> ${exp.end_date}` : '')}
                          </div>
                        ) : null}
                        {exp.description ? (
                          <div className="whitespace-pre-line mt-1">
                            {exp.description}
                          </div>
                        ) : null}
                      </div>
                    ))
                ) : (
                  <div className="text-slate-400">Ajoutez vos expériences professionnelles.</div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

