import React, { useState } from 'react';
import { Title, useNotify } from 'react-admin';
import { useNavigate, useParams } from 'react-router-dom';
import Editor from '@monaco-editor/react';
import { WhatIfPanel } from '../components/WhatIfPanel';
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Box,
  Button,
  Chip,
  CircularProgress,
  Divider,
  FormControl,
  FormControlLabel,
  FormLabel,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Stack,
  Switch,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';

const apiBase = (import.meta.env.VITE_API_URL ?? '') + '/api';

interface RuleForm {
  name: string;
  description: string;
  expression: string;
  action: 'book' | 'reject';
  rejection_reason: string;
  is_active: boolean;
  priority: number;
}

const EMPTY_FORM: RuleForm = {
  name: '',
  description: '',
  expression: '',
  action: 'book',
  rejection_reason: '',
  is_active: true,
  priority: 0,
};

const CONTEXT_FIELDS = [
  { name: 'side',         type: 'str',   example: '"Buy"' },
  { name: 'quantity',     type: 'int',   example: '100' },
  { name: 'price',        type: 'float', example: '2.35' },
  { name: 'exchange_mic', type: 'str',   example: '"XCBO"' },
  { name: 'account_ref',  type: 'str',   example: '"ACCT001"' },
  { name: 'occ_symbol',   type: 'str',   example: '"AAPL  250117C00150000"' },
  { name: 'underlying',   type: 'str',   example: '"AAPL"' },
  { name: 'option_type',  type: 'str',   example: '"C" or "P"' },
  { name: 'strike',       type: 'float', example: '150.0' },
  { name: 'expiration',   type: 'date',  example: 'date(2025, 1, 17)' },
  { name: 'trade_date',   type: 'date',  example: 'date(2025, 1, 10)' },
];

export const AutoActionRuleEditor: React.FC<{ mode: 'create' | 'edit' }> = ({ mode }) => {
  const { id } = useParams<{ id: string }>();
  const notify = useNotify();
  const navigate = useNavigate();

  const [form, setForm] = useState<RuleForm>(EMPTY_FORM);
  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(mode === 'edit');
  const [validateStatus, setValidateStatus] = useState<{
    checked: boolean;
    valid: boolean;
    error: string | null;
  }>({ checked: false, valid: false, error: null });

  React.useEffect(() => {
    if (mode === 'edit' && id) {
      fetch(`${apiBase}/auto-action-rules/${id}`)
        .then((r) => r.json())
        .then((data) => {
          setForm({
            name: data.name ?? '',
            description: data.description ?? '',
            expression: data.expression ?? '',
            action: data.action ?? 'book',
            rejection_reason: data.rejection_reason ?? '',
            is_active: data.is_active ?? true,
            priority: data.priority ?? 0,
          });
        })
        .catch(() => notify('Failed to load rule', { type: 'error' }))
        .finally(() => setInitialLoading(false));
    }
  }, [mode, id]);

  const handleChange = (field: keyof RuleForm, value: unknown) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    setValidateStatus({ checked: false, valid: false, error: null });
  };

  const handleValidate = async () => {
    try {
      const res = await fetch(`${apiBase}/auto-action-rules/validate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ expression: form.expression }),
      });
      const data = await res.json();
      setValidateStatus({
        checked: true,
        valid: data.valid,
        error: data.valid ? null : (data.error ?? 'Invalid expression'),
      });
    } catch {
      notify('Network error during validation', { type: 'error' });
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (form.action === 'reject' && !form.rejection_reason.trim()) {
      notify('Rejection reason is required when action is "Reject"', { type: 'error' });
      return;
    }
    setLoading(true);
    try {
      const payload = {
        name: form.name,
        description: form.description || null,
        expression: form.expression,
        action: form.action,
        rejection_reason: form.action === 'reject' ? form.rejection_reason : null,
        is_active: form.is_active,
        priority: form.priority,
      };
      const url =
        mode === 'create'
          ? `${apiBase}/auto-action-rules`
          : `${apiBase}/auto-action-rules/${id}`;
      const res = await fetch(url, {
        method: mode === 'create' ? 'POST' : 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        const detail = typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail);
        notify(detail ?? 'Save failed', { type: 'error' });
        return;
      }
      notify(mode === 'create' ? 'Rule created' : 'Rule updated', { type: 'success' });
      navigate('/auto-action-rules');
    } catch {
      notify('Network error', { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  if (initialLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box sx={{ maxWidth: 900, mx: 'auto', p: 3 }}>
      <Title title={mode === 'create' ? 'Create Auto-Action Rule' : 'Edit Auto-Action Rule'} />

      <Paper variant="outlined" sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" fontWeight={700} gutterBottom>
          {mode === 'create' ? 'Create Auto-Action Rule' : 'Edit Auto-Action Rule'}
        </Typography>
        <Divider sx={{ mb: 3 }} />

        <Box component="form" onSubmit={handleSubmit}>
          <Stack spacing={2.5}>
            {/* Name */}
            <TextField
              label="Name"
              required
              fullWidth
              size="small"
              value={form.name}
              onChange={(e) => handleChange('name', e.target.value)}
              placeholder="e.g. Auto-book small AAPL buys"
            />

            {/* Description */}
            <TextField
              label="Description"
              fullWidth
              size="small"
              value={form.description}
              onChange={(e) => handleChange('description', e.target.value)}
              placeholder="Optional explanation"
            />

            {/* Action + Priority + Active row */}
            <Stack direction="row" spacing={2} alignItems="flex-end">
              <FormControl size="small" sx={{ minWidth: 160 }}>
                <InputLabel>Action *</InputLabel>
                <Select
                  label="Action *"
                  value={form.action}
                  onChange={(e) => handleChange('action', e.target.value as 'book' | 'reject')}
                >
                  <MenuItem value="book">Book</MenuItem>
                  <MenuItem value="reject">Reject</MenuItem>
                </Select>
              </FormControl>
              <TextField
                label="Priority"
                type="number"
                size="small"
                sx={{ width: 160 }}
                value={form.priority}
                onChange={(e) => handleChange('priority', Number(e.target.value))}
                helperText="Lower = evaluated first"
              />
              <FormControlLabel
                control={
                  <Switch
                    checked={form.is_active}
                    onChange={(e) => handleChange('is_active', e.target.checked)}
                  />
                }
                label="Active"
                sx={{ ml: 1 }}
              />
            </Stack>

            {/* Rejection reason (conditional) */}
            {form.action === 'reject' && (
              <TextField
                label="Rejection Reason"
                required
                fullWidth
                size="small"
                inputProps={{ maxLength: 500 }}
                value={form.rejection_reason}
                onChange={(e) => handleChange('rejection_reason', e.target.value)}
                placeholder="e.g. Large position limit exceeded by rule"
                helperText={`${form.rejection_reason.length}/500`}
              />
            )}

            {/* Expression editor */}
            <Box>
              <FormLabel sx={{ display: 'block', mb: 1, fontSize: '0.75rem', fontWeight: 600 }}>
                Expression *
              </FormLabel>
              <Box
                sx={{
                  border: 1,
                  borderColor: 'divider',
                  borderRadius: 1,
                  overflow: 'hidden',
                  '&:hover': { borderColor: 'text.primary' },
                  '&:focus-within': {
                    borderColor: 'primary.main',
                    borderWidth: 2,
                  },
                }}
              >
                <Editor
                  height="180px"
                  defaultLanguage="python"
                  value={form.expression}
                  onChange={(value) => handleChange('expression', value ?? '')}
                  options={{
                    minimap: { enabled: false },
                    lineNumbers: 'off',
                    scrollBeyondLastLine: false,
                    wordWrap: 'on',
                    fontSize: 13,
                    padding: { top: 8, bottom: 8 },
                  }}
                />
              </Box>

              {/* Validate bar */}
              <Stack direction="row" alignItems="center" spacing={1.5} sx={{ mt: 1 }}>
                <Button
                  type="button"
                  size="small"
                  variant="outlined"
                  startIcon={<PlayArrowIcon />}
                  onClick={handleValidate}
                >
                  Validate Expression
                </Button>
                {validateStatus.checked && validateStatus.valid && (
                  <Chip
                    icon={<CheckCircleIcon />}
                    label="Valid"
                    color="success"
                    size="small"
                    variant="outlined"
                  />
                )}
                {validateStatus.checked && !validateStatus.valid && (
                  <Typography variant="caption" color="error">
                    {validateStatus.error}
                  </Typography>
                )}
              </Stack>
            </Box>

            {/* Field reference accordion */}
            <Accordion variant="outlined" disableGutters>
              <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                <Typography variant="body2" fontWeight={600}>
                  Available Context Variables
                </Typography>
              </AccordionSummary>
              <AccordionDetails sx={{ p: 0 }}>
                <Table size="small">
                  <TableHead>
                    <TableRow sx={{ bgcolor: 'grey.50' }}>
                      <TableCell sx={{ fontWeight: 600, fontSize: '0.75rem' }}>Variable</TableCell>
                      <TableCell sx={{ fontWeight: 600, fontSize: '0.75rem' }}>Type</TableCell>
                      <TableCell sx={{ fontWeight: 600, fontSize: '0.75rem' }}>Example</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {CONTEXT_FIELDS.map((f) => (
                      <TableRow key={f.name} hover>
                        <TableCell>
                          <Typography
                            component="code"
                            variant="caption"
                            sx={{ fontFamily: 'monospace', color: 'primary.main' }}
                          >
                            {f.name}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Typography variant="caption" color="text.secondary">{f.type}</Typography>
                        </TableCell>
                        <TableCell>
                          <Typography
                            component="code"
                            variant="caption"
                            sx={{ fontFamily: 'monospace' }}
                          >
                            {f.example}
                          </Typography>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
                <Box sx={{ px: 2, py: 1 }}>
                  <Typography variant="caption" color="text.secondary">
                    Tip: Use <code>date(YYYY, M, D)</code> for date comparisons.
                  </Typography>
                </Box>
              </AccordionDetails>
            </Accordion>
          </Stack>

          {/* Form actions */}
          <Stack direction="row" spacing={1.5} sx={{ mt: 3 }}>
            <Button type="submit" variant="contained" disabled={loading}>
              {loading ? 'Saving…' : mode === 'create' ? 'Create Rule' : 'Save Changes'}
            </Button>
            <Button
              type="button"
              variant="outlined"
              onClick={() => navigate('/auto-action-rules')}
            >
              Cancel
            </Button>
          </Stack>
        </Box>
      </Paper>

      {/* What-If Panel (edit mode only) */}
      {mode === 'edit' && id && <WhatIfPanel ruleId={id} />}
    </Box>
  );
};
