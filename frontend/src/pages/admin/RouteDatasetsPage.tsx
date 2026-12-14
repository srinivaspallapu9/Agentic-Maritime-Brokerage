import React, { useEffect, useState } from 'react';
import api from '../../services/api';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { RouteDataset } from '../../types';
import { Database, UploadCloud, CheckCircle2, AlertCircle, Play, Anchor } from 'lucide-react';

export const RouteDatasetsPage: React.FC = () => {
  const [datasets, setDatasets] = useState<RouteDataset[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [activatingId, setActivatingId] = useState<string | null>(null);
  const [uploadMessage, setUploadMessage] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const fetchDatasets = async () => {
    try {
      const res = await api.get('/admin/routes/datasets');
      setDatasets(res.data);
    } catch (err) {
      console.error('Failed to load datasets', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDatasets();
  }, []);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setUploadMessage(null);
    setUploadError(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await api.post('/admin/routes/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setUploadMessage(res.data.message);
      await fetchDatasets();
    } catch (err: any) {
      setUploadError(err.response?.data?.detail || 'Failed to upload and validate CSV dataset.');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleActivateDataset = async (datasetId: string) => {
    setActivatingId(datasetId);
    try {
      await api.post(`/admin/routes/datasets/${datasetId}/activate`);
      await fetchDatasets();
    } catch (err) {
      console.error('Failed to activate dataset', err);
    } finally {
      setActivatingId(null);
    }
  };

  return (
    <div className="space-y-6 font-sans">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-stonegrey-300 pb-5">
        <div>
          <div className="flex items-center space-x-2 text-brass-700 text-xs font-mono font-bold uppercase tracking-widest mb-1">
            <Anchor className="w-3.5 h-3.5 text-brass-600" />
            <span>CARRIER MATRIX & ROUTE SCHEDULE MANAGEMENT</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-harbor-900 tracking-tight">
            Route Datasets & Engine Versions
          </h1>
          <p className="text-xs text-harbor-500 mt-1 font-mono">
            Validate, version, and activate verified maritime route schedule records.
          </p>
        </div>

        <div>
          <label className="cursor-pointer inline-flex items-center px-4 py-2.5 bg-brass-500 hover:bg-brass-600 text-white rounded-lg text-xs font-bold font-mono uppercase tracking-wider shadow-sm transition-colors border border-brass-600">
            <UploadCloud className="w-4 h-4 mr-2" />
            <span>Upload New CSV Dataset</span>
            <input
              type="file"
              accept=".csv"
              className="hidden"
              onChange={handleFileUpload}
              disabled={uploading}
            />
          </label>
        </div>
      </div>

      {uploadMessage && (
        <div className="bg-seagreen-50 border border-seagreen-200 p-4 rounded-xl flex items-center space-x-3 text-seagreen-800 text-xs font-mono">
          <CheckCircle2 className="w-5 h-5 text-seagreen-600 flex-shrink-0" />
          <span>{uploadMessage}</span>
        </div>
      )}

      {uploadError && (
        <div className="bg-rose-50 border border-rose-200 p-4 rounded-xl flex items-center space-x-3 text-rose-800 text-xs font-mono">
          <AlertCircle className="w-5 h-5 text-rose-600 flex-shrink-0" />
          <span>{uploadError}</span>
        </div>
      )}

      <Card title="Dataset Versions History" subtitle="Immutable versions of carrier schedules loaded into memory">
        {loading ? (
          <div className="py-12 text-center text-harbor-400 text-xs font-mono">Loading route datasets...</div>
        ) : datasets.length === 0 ? (
          <div className="py-12 text-center text-harbor-500 text-xs font-mono">No datasets uploaded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-stonegrey-200 text-xs">
              <thead className="bg-paper-100 text-harbor-700 font-mono uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3 px-4 text-left">Version</th>
                  <th className="py-3 px-4 text-left">Filename</th>
                  <th className="py-3 px-4 text-right">Total Records</th>
                  <th className="py-3 px-4 text-right">Valid Records</th>
                  <th className="py-3 px-4 text-center">Status</th>
                  <th className="py-3 px-4 text-right">Uploaded At</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stonegrey-100 font-medium text-harbor-800">
                {datasets.map((d) => (
                  <tr key={d.id} className="hover:bg-paper-50/80 transition-colors">
                    <td className="py-3.5 px-4 font-mono font-bold text-harbor-900">
                      <span className="bg-paper-100 px-2 py-0.5 rounded border border-stonegrey-300">
                        {d.version}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 font-mono text-harbor-600">{d.filename}</td>
                    <td className="py-3.5 px-4 text-right font-mono">{d.total_records}</td>
                    <td className="py-3.5 px-4 text-right font-mono font-bold text-seagreen-700">{d.valid_records}</td>
                    <td className="py-3.5 px-4 text-center">
                      <Badge variant={d.is_active ? 'success' : 'slate'}>
                        {d.is_active ? 'ACTIVE' : d.status}
                      </Badge>
                    </td>
                    <td className="py-3.5 px-4 text-right text-harbor-500 font-mono">
                      {new Date(d.uploaded_at).toLocaleString()}
                    </td>
                    <td className="py-3.5 px-4 text-right">
                      {!d.is_active && (
                        <Button
                          size="sm"
                          variant="brass"
                          loading={activatingId === d.id}
                          onClick={() => handleActivateDataset(d.id)}
                          className="font-bold uppercase tracking-wider text-[10px]"
                        >
                          <Play className="w-3 h-3 mr-1" />
                          Activate
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};
