import { useMemo, useState } from "react";
import ModernCVTemplate from "../../components/templates/ModernCVTemplate";
import { modernCVMockData } from "../../data/cvData";
import { exportToPDF } from "../../utils/exportToPDF";
import { useUI } from "../../context/UIContext";

export default function ModernCVPlaygroundPage() {
  const [cvData, setCvData] = useState(modernCVMockData);
  const [isExporting, setIsExporting] = useState(false);
  const [photoPreview, setPhotoPreview] = useState("");
  const { addToast } = useUI();

  const canAnimate = useMemo(() => !isExporting, [isExporting]);

  const handlePhotoUpload = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const objectUrl = URL.createObjectURL(file);
    setPhotoPreview(objectUrl);
    setCvData((prev) => ({
      ...prev,
      personalInfo: { ...prev.personalInfo, photoUrl: objectUrl },
    }));
    addToast({ title: "Photo chargée", message: "La photo est appliquée au template." });
  };

  const handleExportPdf = async () => {
    try {
      setIsExporting(true);
      await exportToPDF("modern-cv-a4", "cv-moderne-pixel-perfect.pdf");
      addToast({ title: "Export terminé", message: "Le PDF a été généré avec succès." });
    } catch (error) {
      addToast({
        title: "Erreur export",
        message: error?.message || "Impossible de générer le PDF.",
      });
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="glass-panel p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold">Modern CV Template (WYSIWYG)</h1>
          <p className="text-xs text-slate-500">
            Mise en page A4 fixe, export PDF pixel-perfect depuis le composant React.
          </p>
        </div>
        <button
          type="button"
          onClick={handleExportPdf}
          disabled={isExporting}
          className="px-4 py-2 rounded-lg bg-profolio-green text-slate-950 text-sm font-medium hover:bg-profolio-greenDark disabled:opacity-60"
        >
          {isExporting ? "Export en cours..." : "Exporter en PDF"}
        </button>
      </div>

      <div className="overflow-auto rounded-xl border border-slate-200/70 bg-slate-100 p-4">
        <ModernCVTemplate
          data={cvData}
          animate={canAnimate}
          photoPreview={photoPreview}
          onPhotoUpload={handlePhotoUpload}
        />
      </div>
    </div>
  );
}

