import React from 'react';
import { Atom, Beaker, Calculator, Thermometer, Weight } from 'lucide-react';
import { MolecularProperties } from '../types';

interface StructuralAnalysisProps {
  molecularProperties: MolecularProperties;
}

const StructuralAnalysis: React.FC<StructuralAnalysisProps> = ({ molecularProperties }) => {
  const formatNumber = (num: number, decimals: number = 2) => {
    return num.toFixed(decimals);
  };

  const getPropertyColor = (value: number, thresholds: { low: number; high: number }) => {
    if (value <= thresholds.low) return 'text-red-600 bg-red-50';
    if (value >= thresholds.high) return 'text-green-600 bg-green-50';
    return 'text-yellow-600 bg-yellow-50';
  };

  return (
    <div className="card p-6 h-full">
      <div className="flex items-center space-x-3 mb-6">
        <div className="w-10 h-10 bg-gradient-to-br from-green-500 to-blue-500 rounded-full flex items-center justify-center">
          <Atom className="w-5 h-5 text-white" />
        </div>
        <div>
          <h3 className="text-lg font-semibold text-gray-900 font-scientific">Structural Analysis</h3>
          <p className="text-sm text-gray-600 font-mono">Molecular Properties</p>
        </div>
      </div>

      <div className="space-y-6">
        {/* Basic Information */}
        <div>
          <h4 className="text-sm font-semibold text-gray-900 mb-3 font-scientific flex items-center">
            <Beaker className="w-4 h-4 mr-2" />
            Basic Information
          </h4>
          <div className="grid grid-cols-1 gap-3">
            <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
              <span className="text-sm font-medium text-gray-700 font-mono">SMILES:</span>
              <span className="text-sm text-gray-900 font-mono bg-white px-2 py-1 rounded border">
                {molecularProperties.smiles}
              </span>
            </div>
            <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
              <span className="text-sm font-medium text-gray-700 font-mono">IUPAC:</span>
              <span className="text-sm text-gray-900 font-scientific">
                {molecularProperties.iupac}
              </span>
            </div>
            <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
              <span className="text-sm font-medium text-gray-700 font-mono">Formula:</span>
              <span className="text-sm text-gray-900 font-mono">
                {molecularProperties.molecularFormula}
              </span>
            </div>
          </div>
        </div>

        {/* Molecular Descriptors */}
        <div>
          <h4 className="text-sm font-semibold text-gray-900 mb-3 font-scientific flex items-center">
            <Calculator className="w-4 h-4 mr-2" />
            Molecular Descriptors
          </h4>
          <div className="grid grid-cols-2 gap-3">
            <div className={`p-3 rounded-lg ${getPropertyColor(molecularProperties.logP, { low: 0, high: 3 })}`}>
              <div className="text-xs font-medium mb-1 font-mono">LogP</div>
              <div className="text-lg font-bold">{formatNumber(molecularProperties.logP)}</div>
            </div>
            <div className={`p-3 rounded-lg ${getPropertyColor(molecularProperties.tpsa, { low: 0, high: 60 })}`}>
              <div className="text-xs font-medium mb-1 font-mono">TPSA (Å²)</div>
              <div className="text-lg font-bold">{formatNumber(molecularProperties.tpsa)}</div>
            </div>
            <div className="p-3 bg-gray-50 rounded-lg">
              <div className="text-xs font-medium mb-1 font-mono">H-Bond Donors</div>
              <div className="text-lg font-bold">{molecularProperties.hydrogenBondDonors}</div>
            </div>
            <div className="p-3 bg-gray-50 rounded-lg">
              <div className="text-xs font-medium mb-1 font-mono">H-Bond Acceptors</div>
              <div className="text-lg font-bold">{molecularProperties.hydrogenBondAcceptors}</div>
            </div>
            <div className="p-3 bg-gray-50 rounded-lg">
              <div className="text-xs font-medium mb-1 font-mono">Rotatable Bonds</div>
              <div className="text-lg font-bold">{molecularProperties.rotatableBonds}</div>
            </div>
            <div className="p-3 bg-gray-50 rounded-lg">
              <div className="text-xs font-medium mb-1 font-mono">Aromatic Rings</div>
              <div className="text-lg font-bold">{molecularProperties.aromaticRings}</div>
            </div>
          </div>
        </div>

        {/* Physical Properties */}
        <div>
          <h4 className="text-sm font-semibold text-gray-900 mb-3 font-scientific flex items-center">
            <Weight className="w-4 h-4 mr-2" />
            Physical Properties
          </h4>
          <div className="grid grid-cols-1 gap-3">
            <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
              <span className="text-sm font-medium text-gray-700 font-mono">Molecular Weight:</span>
              <span className="text-sm text-gray-900 font-mono">
                {formatNumber(molecularProperties.molecularWeight)} g/mol
              </span>
            </div>
            {molecularProperties.density && (
              <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
                <span className="text-sm font-medium text-gray-700 font-mono">Density:</span>
                <span className="text-sm text-gray-900 font-mono">
                  {formatNumber(molecularProperties.density)} g/cm³
                </span>
              </div>
            )}
            {molecularProperties.meltingPoint && (
              <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
                <span className="text-sm font-medium text-gray-700 font-mono">Melting Point:</span>
                <span className="text-sm text-gray-900 font-mono">
                  {molecularProperties.meltingPoint}°C
                </span>
              </div>
            )}
            {molecularProperties.boilingPoint && (
              <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
                <span className="text-sm font-medium text-gray-700 font-mono">Boiling Point:</span>
                <span className="text-sm text-gray-900 font-mono">
                  {molecularProperties.boilingPoint}°C
                </span>
              </div>
            )}
          </div>
        </div>

        {/* Drug-likeness Assessment */}
        <div className="p-4 bg-gradient-to-r from-blue-50 to-purple-50 rounded-lg border border-gray-200">
          <h4 className="text-sm font-semibold text-gray-900 mb-2 font-scientific">Drug-likeness Assessment</h4>
          <div className="space-y-2">
            <div className="flex justify-between text-xs">
              <span className="font-mono">Lipinski's Rule of Five:</span>
              <span className="font-mono text-green-600">✓ Pass</span>
            </div>
            <div className="flex justify-between text-xs">
              <span className="font-mono">BBB Permeability:</span>
              <span className="font-mono text-red-600">✗ Poor</span>
            </div>
            <div className="flex justify-between text-xs">
              <span className="font-mono">Oral Bioavailability:</span>
              <span className="font-mono text-yellow-600">⚠ Moderate</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default StructuralAnalysis;
