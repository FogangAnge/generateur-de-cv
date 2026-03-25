async function getHtml2PdfLib() {
  // Compat Vite/ESM/CJS: selon l'environnement, html2pdf peut être exposé
  // soit en default export, soit en module lui-même.
  const mod = await import("html2pdf.js");
  return mod?.default || mod;
}

export async function exportToPDF(elementId, filename = "cv-moderne.pdf") {
  const target = document.getElementById(elementId);
  if (!target) throw new Error("Élément PDF introuvable.");
  const html2pdf = await getHtml2PdfLib();
  if (typeof html2pdf !== "function") {
    throw new Error("Librairie html2pdf non disponible.");
  }

  const options = {
    margin: 0,
    filename,
    image: { type: "jpeg", quality: 1 },
    html2canvas: {
      scale: 2,
      useCORS: true,
      backgroundColor: "#ffffff",
      logging: false,
    },
    jsPDF: {
      unit: "px",
      format: [794, 1123], // A4 portrait à 96dpi
      orientation: "portrait",
    },
    pagebreak: { mode: ["css", "legacy"] },
  };

  try {
    await html2pdf().set(options).from(target).save();
  } catch (error) {
    const reason = error?.message || "Erreur inconnue";
    throw new Error(`Export PDF échoué: ${reason}`);
  }
}

