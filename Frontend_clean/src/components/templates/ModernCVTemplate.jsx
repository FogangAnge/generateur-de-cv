import { motion } from "framer-motion";
import { FaEnvelope, FaMapMarkerAlt, FaPhoneAlt, FaUserCircle } from "react-icons/fa";

const sectionTitleClass =
  "text-[10px] font-bold tracking-[0.06em] text-[#1e4f74] border-b border-[#1e4f74] pb-1 mb-2";

function ListBullets({ items, className = "" }) {
  return (
    <ul className={`space-y-1 ${className}`}>
      {(items || []).map((item) => (
        <li key={item} className="text-[10px] leading-[1.25] flex gap-1">
          <span className="mt-[2px]">-</span>
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}

export default function ModernCVTemplate({
  data,
  animate = true,
  photoPreview,
  onPhotoUpload,
}) {
  const Wrapper = animate ? motion.div : "div";
  const wrapperProps = animate
    ? { initial: { opacity: 0, y: 8 }, animate: { opacity: 1, y: 0 }, transition: { duration: 0.25 } }
    : {};

  const photoSrc = photoPreview || data?.personalInfo?.photoUrl || "";

  return (
    <Wrapper
      id="modern-cv-a4"
      className="cv-a4-sheet bg-[#f9fbfd] text-[#0f172a] shadow-xl"
      {...wrapperProps}
    >
      <div className="h-full p-6 grid grid-cols-[30%_70%] gap-4">
        {/* Colonne gauche */}
        <aside className="h-full">
          <div className="bg-[#2F5D7C] text-white rounded-sm overflow-hidden">
            <div className="p-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h1 className="text-[15px] font-bold leading-[1.15] uppercase">
                    {data.personalInfo.fullName}
                  </h1>
                  <p className="text-[10px] opacity-95 mt-1">{data.personalInfo.title}</p>
                </div>
                <div className="w-[72px] h-[72px] rounded-sm bg-white/15 border border-white/30 overflow-hidden shrink-0">
                  {photoSrc ? (
                    <img src={photoSrc} alt="Photo profil" className="w-full h-full object-cover" />
                  ) : (
                    <div className="w-full h-full flex items-center justify-center">
                      <FaUserCircle className="text-white/80 text-4xl" />
                    </div>
                  )}
                </div>
              </div>
              <label className="mt-2 inline-flex text-[9px] bg-white/15 px-2 py-1 rounded cursor-pointer hover:bg-white/25 transition-colors">
                Importer photo
                <input type="file" accept="image/*" className="hidden" onChange={onPhotoUpload} />
              </label>
            </div>
          </div>

          <div className="mt-3 space-y-3">
            <section>
              <h2 className={sectionTitleClass}>COORDONNÉES</h2>
              <div className="space-y-1 text-[10px]">
                <div className="flex items-center gap-1.5"><FaEnvelope className="text-[#2F5D7C]" />{data.personalInfo.email}</div>
                <div className="flex items-center gap-1.5"><FaPhoneAlt className="text-[#2F5D7C]" />{data.personalInfo.phone}</div>
                <div className="flex items-center gap-1.5"><FaMapMarkerAlt className="text-[#2F5D7C]" />{data.personalInfo.location}</div>
              </div>
            </section>

            <section>
              <h2 className={sectionTitleClass}>FORMATION</h2>
              <div className="space-y-2">
                {data.education.map((edu) => (
                  <div key={`${edu.period}-${edu.degree}`} className="grid grid-cols-[54px_1fr] gap-2">
                    <div className="bg-[#e1edf6] text-[9px] font-semibold px-1 py-1 h-fit">{edu.period}</div>
                    <div>
                      <div className="text-[10px] font-semibold leading-[1.2]">{edu.degree}</div>
                      <div className="text-[9px] text-slate-600">{edu.school}</div>
                    </div>
                  </div>
                ))}
              </div>
            </section>

            <section>
              <h2 className={sectionTitleClass}>COMPÉTENCES TECHNIQUES</h2>
              <ListBullets items={data.skills.technical} />
            </section>

            <section>
              <h2 className={sectionTitleClass}>OUTILS INFORMATIQUES</h2>
              <ListBullets items={data.tools} />
            </section>

            <section>
              <h2 className={sectionTitleClass}>LANGUES</h2>
              <ListBullets items={data.languages} />
            </section>
          </div>
        </aside>

        {/* Colonne droite */}
        <main className="h-full space-y-4">
          <section className="bg-white border border-slate-200 p-3 rounded-sm">
            <h2 className={sectionTitleClass}>PROFIL PROFESSIONNEL</h2>
            <p className="text-[10px] leading-[1.35] text-slate-700">{data.profile}</p>
          </section>

          <section className="bg-white border border-slate-200 p-3 rounded-sm">
            <h2 className={sectionTitleClass}>COMPÉTENCES PRINCIPALES</h2>
            <div className="grid grid-cols-2 gap-3">
              <ListBullets items={data.skills.mainLeft} />
              <ListBullets items={data.skills.mainRight} />
            </div>
          </section>

          <section className="bg-white border border-slate-200 p-3 rounded-sm">
            <h2 className={sectionTitleClass}>EXPÉRIENCES PROFESSIONNELLES</h2>
            <div className="space-y-3">
              {data.experiences.map((exp) => (
                <div key={`${exp.period}-${exp.role}`} className="grid grid-cols-[68px_1fr] gap-2 border-b border-slate-100 pb-2">
                  <div className="bg-[#d8e8f4] text-[9px] font-semibold px-1 py-1 h-fit">{exp.period}</div>
                  <div>
                    <div className="text-[10px] font-semibold leading-[1.2]">{exp.role}</div>
                    <div className="text-[9px] text-slate-600 mb-1">{exp.company}</div>
                    <ListBullets items={exp.missions} />
                  </div>
                </div>
              ))}
            </div>
          </section>
        </main>
      </div>
    </Wrapper>
  );
}

