import { useEffect, useRef, useState, useCallback } from 'react';
import { fabric } from 'fabric';
import { Upload, Type, Pi, Loader2, Settings } from 'lucide-react';
import { useStore } from '../store';
import { ocrApi } from '../api';

const ImagePanel = () => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const fabricRef = useRef<fabric.Canvas | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const selectionRectRef = useRef<fabric.Rect | null>(null);
  const isDrawingRef = useRef(false);
  const startPointRef = useRef<{ x: number; y: number } | null>(null);

  const {
    uploadedImage,
    setUploadedImage,
    selectionMode,
    setSelectionMode,
    textModel,
    setTextModel,
    formulaModel,
    setFormulaModel,
    setExtractionResult,
    setIsExtracting,
    isExtracting,
    darkMode,
    setOutputFormat,
  } = useStore();

  const [showModelDropdown, setShowModelDropdown] = useState(false);
  const [showFormulaModelDropdown, setShowFormulaModelDropdown] = useState(false);

  // Initialize Fabric.js canvas
  useEffect(() => {
    if (!canvasRef.current) return;

    const canvas = new fabric.Canvas(canvasRef.current, {
      selection: false,
      backgroundColor: darkMode ? '#1f2937' : '#f3f4f6',
    });

    fabricRef.current = canvas;

    // Handle window resize
    const handleResize = () => {
      if (containerRef.current && fabricRef.current) {
        const width = containerRef.current.offsetWidth;
        const height = containerRef.current.offsetHeight - 120; // Account for toolbar
        fabricRef.current.setDimensions({ width, height });
        fabricRef.current.renderAll();
      }
    };

    handleResize();
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      canvas.dispose();
    };
  }, []);

  // Update canvas background on theme change
  useEffect(() => {
    if (fabricRef.current) {
      fabricRef.current.backgroundColor = darkMode ? '#1f2937' : '#f3f4f6';
      fabricRef.current.renderAll();
    }
  }, [darkMode]);

  // Load image when uploaded
  useEffect(() => {
    if (!uploadedImage || !fabricRef.current) return;

    fabric.Image.fromURL(uploadedImage, (img) => {
      const canvas = fabricRef.current!;
      canvas.clear();

      // Scale image to fit canvas
      const maxWidth = canvas.getWidth();
      const maxHeight = canvas.getHeight();
      const scale = Math.min(
        maxWidth / (img.width || 1),
        maxHeight / (img.height || 1),
        1
      );

      img.scale(scale);
      img.set({
        left: (maxWidth - (img.width || 0) * scale) / 2,
        top: (maxHeight - (img.height || 0) * scale) / 2,
        selectable: false,
        evented: false,
      });

      canvas.add(img);
      canvas.renderAll();
    });
  }, [uploadedImage]);

  // Set up selection drawing
  useEffect(() => {
    const canvas = fabricRef.current;
    if (!canvas) return;

    const handleMouseDown = (opt: fabric.IEvent) => {
      if (!uploadedImage) return;
      
      isDrawingRef.current = true;
      const pointer = canvas.getPointer(opt.e);
      startPointRef.current = { x: pointer.x, y: pointer.y };

      // Remove previous selection
      if (selectionRectRef.current) {
        canvas.remove(selectionRectRef.current);
      }

      // Create new selection rectangle
      const rect = new fabric.Rect({
        left: pointer.x,
        top: pointer.y,
        width: 0,
        height: 0,
        fill: 'rgba(14, 165, 233, 0.2)',
        stroke: selectionMode === 'formula' ? '#10b981' : '#0ea5e9',
        strokeWidth: 2,
        strokeDashArray: [5, 5],
        selectable: false,
        evented: false,
      });

      selectionRectRef.current = rect;
      canvas.add(rect);
    };

    const handleMouseMove = (opt: fabric.IEvent) => {
      if (!isDrawingRef.current || !startPointRef.current || !selectionRectRef.current) return;

      const pointer = canvas.getPointer(opt.e);
      const rect = selectionRectRef.current;

      const width = pointer.x - startPointRef.current.x;
      const height = pointer.y - startPointRef.current.y;

      rect.set({
        left: width > 0 ? startPointRef.current.x : pointer.x,
        top: height > 0 ? startPointRef.current.y : pointer.y,
        width: Math.abs(width),
        height: Math.abs(height),
      });

      canvas.renderAll();
    };

    const handleMouseUp = async () => {
      if (!isDrawingRef.current || !selectionRectRef.current) return;
      isDrawingRef.current = false;

      const rect = selectionRectRef.current;
      const width = rect.width || 0;
      const height = rect.height || 0;

      // Only process if selection is meaningful
      if (width > 10 && height > 10) {
        await extractFromSelection(rect);
      }
    };

    canvas.on('mouse:down', handleMouseDown);
    canvas.on('mouse:move', handleMouseMove);
    canvas.on('mouse:up', handleMouseUp);

    return () => {
      canvas.off('mouse:down', handleMouseDown);
      canvas.off('mouse:move', handleMouseMove);
      canvas.off('mouse:up', handleMouseUp);
    };
  }, [uploadedImage, selectionMode, textModel]);

  // Extract text/formula from selection
  const extractFromSelection = useCallback(async (rect: fabric.Rect) => {
    if (!fabricRef.current || !uploadedImage) return;

    setIsExtracting(true);
    setExtractionResult(null);

    try {
      // Create a temporary canvas to crop the selection
      const tempCanvas = document.createElement('canvas');
      const ctx = tempCanvas.getContext('2d')!;
      
      // Get the image element from fabric canvas
      const fabricCanvas = fabricRef.current;
      const objects = fabricCanvas.getObjects('image');
      if (objects.length === 0) return;

      const fabricImage = objects[0] as fabric.Image;
      const imgElement = fabricImage.getElement() as HTMLImageElement;
      
      // Calculate the actual coordinates on the original image
      const scale = fabricImage.scaleX || 1;
      const imgLeft = fabricImage.left || 0;
      const imgTop = fabricImage.top || 0;

      const cropX = ((rect.left || 0) - imgLeft) / scale;
      const cropY = ((rect.top || 0) - imgTop) / scale;
      const cropWidth = (rect.width || 0) / scale;
      const cropHeight = (rect.height || 0) / scale;

      // Set canvas size and draw cropped region
      tempCanvas.width = cropWidth;
      tempCanvas.height = cropHeight;
      ctx.drawImage(
        imgElement,
        cropX, cropY, cropWidth, cropHeight,
        0, 0, cropWidth, cropHeight
      );

      // Convert to base64
      const croppedImage = tempCanvas.toDataURL('image/png');

      // Call OCR API
      const model = selectionMode === 'formula' ? formulaModel : textModel;
      console.log('[ImagePanel] Calling OCR API:', { model, selectionMode });
      const result = await ocrApi.extract(croppedImage, model, selectionMode);
      console.log('[ImagePanel] OCR Result:', result);
      
      setExtractionResult(result);
      
      // Auto-switch to preview mode for formulas
      if (selectionMode === 'formula' && result.success) {
        setOutputFormat('preview');
      }
    } catch (error) {
      console.error('Extraction error:', error);
      setExtractionResult({
        success: false,
        error: error instanceof Error ? error.message : 'Unknown error occurred',
            model_used: selectionMode === 'formula' ? formulaModel : textModel,
        extraction_type: selectionMode,
      });
    } finally {
      setIsExtracting(false);
    }
  }, [uploadedImage, selectionMode, textModel, formulaModel, setExtractionResult, setIsExtracting, setOutputFormat]);

  // Handle file upload
  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (event) => {
      setUploadedImage(event.target?.result as string);
      setExtractionResult(null);
    };
    reader.readAsDataURL(file);
  };

  return (
    <div ref={containerRef} className="flex flex-col h-full">
      {/* Toolbar */}
      <div className="flex items-center gap-2 p-3 border-b border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800">
        {/* Upload Button */}
        <label className="flex items-center gap-2 px-3 py-2 bg-primary-500 hover:bg-primary-600 text-white rounded-lg cursor-pointer transition-colors">
          <Upload className="w-4 h-4" />
          <span className="text-sm font-medium">Upload Image</span>
          <input
            type="file"
            accept="image/*"
            onChange={handleFileUpload}
            className="hidden"
          />
        </label>

        <div className="h-6 w-px bg-gray-300 dark:bg-gray-600 mx-2" />

        {/* Selection Mode Toggle */}
        <div className="flex items-center gap-1 bg-gray-100 dark:bg-gray-700 rounded-lg p-1">
          <button
            onClick={() => setSelectionMode('text')}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
              selectionMode === 'text'
                ? 'bg-white dark:bg-gray-600 text-primary-600 dark:text-primary-400 shadow-sm'
                : 'text-gray-600 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white'
            }`}
          >
            <Type className="w-4 h-4" />
            Text
          </button>
          <button
            onClick={() => setSelectionMode('formula')}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
              selectionMode === 'formula'
                ? 'bg-white dark:bg-gray-600 text-green-600 dark:text-green-400 shadow-sm'
                : 'text-gray-600 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white'
            }`}
          >
            <Pi className="w-4 h-4" />
            Formula
          </button>
        </div>

        {/* Model Selection (only for text mode) */}
        {selectionMode === 'text' && (
          <div className="relative">
            <button
              onClick={() => setShowModelDropdown(!showModelDropdown)}
              className="flex items-center gap-2 px-3 py-2 bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 rounded-lg text-sm font-medium transition-colors"
            >
              <Settings className="w-4 h-4" />
              {textModel === 'paddleocr' ? 'PaddleOCR' : textModel === 'easyocr' ? 'EasyOCR' : 'Pix2Text'}
            </button>
            {showModelDropdown && (
              <div className="absolute top-full left-0 mt-1 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg shadow-lg z-10 min-w-[140px]">
                <button
                  onClick={() => { setTextModel('easyocr'); setShowModelDropdown(false); }}
                  className={`w-full px-4 py-2 text-left text-sm hover:bg-gray-100 dark:hover:bg-gray-700 rounded-t-lg ${
                    textModel === 'easyocr' ? 'text-primary-600 dark:text-primary-400 font-medium' : ''
                  }`}
                >
                  EasyOCR
                </button>
                <button
                  onClick={() => { setTextModel('paddleocr'); setShowModelDropdown(false); }}
                  className={`w-full px-4 py-2 text-left text-sm hover:bg-gray-100 dark:hover:bg-gray-700 ${
                    textModel === 'paddleocr' ? 'text-primary-600 dark:text-primary-400 font-medium' : ''
                  }`}
                >
                  PaddleOCR
                </button>
                <button
                  onClick={() => { setTextModel('pix2text'); setShowModelDropdown(false); }}
                  className={`w-full px-4 py-2 text-left text-sm hover:bg-gray-100 dark:hover:bg-gray-700 rounded-b-lg ${
                    textModel === 'pix2text' ? 'text-primary-600 dark:text-primary-400 font-medium' : ''
                  }`}
                >
                  Pix2Text
                </button>
              </div>
            )}
          </div>
        )}

        {/* Formula Model Selection (only for formula mode) */}
        {selectionMode === 'formula' && (
          <div className="relative">
            <button
              onClick={() => setShowFormulaModelDropdown(!showFormulaModelDropdown)}
              className="flex items-center gap-2 px-3 py-2 bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 rounded-lg text-sm font-medium transition-colors"
            >
              <Settings className="w-4 h-4" />
              {formulaModel === 'pix2tex' ? 'pix2tex' : 'Pix2Text'}
            </button>
            {showFormulaModelDropdown && (
              <div className="absolute top-full left-0 mt-1 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg shadow-lg z-10 min-w-[140px]">
                <button
                  onClick={() => { setFormulaModel('pix2tex'); setShowFormulaModelDropdown(false); }}
                  className={`w-full px-4 py-2 text-left text-sm hover:bg-gray-100 dark:hover:bg-gray-700 rounded-t-lg ${
                    formulaModel === 'pix2tex' ? 'text-green-600 dark:text-green-400 font-medium' : ''
                  }`}
                >
                  pix2tex
                </button>
                <button
                  onClick={() => { setFormulaModel('pix2text'); setShowFormulaModelDropdown(false); }}
                  className={`w-full px-4 py-2 text-left text-sm hover:bg-gray-100 dark:hover:bg-gray-700 rounded-b-lg ${
                    formulaModel === 'pix2text' ? 'text-green-600 dark:text-green-400 font-medium' : ''
                  }`}
                >
                  Pix2Text
                </button>
              </div>
            )}
          </div>
        )}

        {/* Loading indicator */}
        {isExtracting && (
          <div className="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400 ml-auto">
            <Loader2 className="w-4 h-4 animate-spin" />
            Extracting...
          </div>
        )}
      </div>

      {/* Canvas Area */}
      <div className="flex-1 relative overflow-hidden p-4">
        {!uploadedImage && (
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="text-center">
              <Upload className="w-16 h-16 mx-auto text-gray-300 dark:text-gray-600 mb-4" />
              <p className="text-gray-500 dark:text-gray-400 text-lg">
                Upload an image to get started
              </p>
              <p className="text-gray-400 dark:text-gray-500 text-sm mt-2">
                Then select a region to extract text or formulas
              </p>
            </div>
          </div>
        )}
        <canvas ref={canvasRef} className="border border-gray-200 dark:border-gray-700 rounded-lg" />
      </div>

      {/* Instructions */}
      {uploadedImage && (
        <div className="px-4 pb-2">
          <p className="text-xs text-gray-500 dark:text-gray-400 text-center">
            {selectionMode === 'text' 
              ? '📝 Draw a rectangle around text to extract it'
              : '🔢 Draw a rectangle around a formula to extract LaTeX'}
          </p>
        </div>
      )}
    </div>
  );
};

export default ImagePanel;
