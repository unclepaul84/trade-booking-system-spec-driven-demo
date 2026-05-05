import React, { useEffect, useState } from 'react';
import { Title, useNotify } from 'react-admin';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  IconButton,
  Paper,
  Switch,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Tooltip,
  Typography,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import EditIcon from '@mui/icons-material/Edit';
import DeleteIcon from '@mui/icons-material/Delete';

const apiBase = (import.meta.env.VITE_API_URL ?? '') + '/api';

interface AutoActionRule {
  id: string;
  name: string;
  description: string | null;
  expression: string;
  action: 'book' | 'reject';
  rejection_reason: string | null;
  is_active: boolean;
  priority: number;
  created_at: string;
  updated_at: string | null;
}

const ACTION_CHIP_COLOR = (action: 'book' | 'reject') =>
  action === 'book' ? 'primary' : 'error';

export const AutoActionRules: React.FC = () => {
  const [rules, setRules] = useState<AutoActionRule[]>([]);
  const [loading, setLoading] = useState(true);
  const [confirmDelete, setConfirmDelete] = useState<string | null>(null);
  const notify = useNotify();
  const navigate = useNavigate();

  const fetchRules = async () => {
    try {
      const res = await fetch(`${apiBase}/auto-action-rules?sort=["priority","ASC"]&range=[0,199]`);
      if (!res.ok) throw new Error('Failed to fetch');
      const data = await res.json();
      setRules(data);
    } catch {
      notify('Failed to load rules', { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRules();
  }, []);

  const handleToggleActive = async (rule: AutoActionRule) => {
    try {
      const res = await fetch(`${apiBase}/auto-action-rules/${rule.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ is_active: !rule.is_active }),
      });
      if (!res.ok) throw new Error('Toggle failed');
      setRules((prev) =>
        prev.map((r) => (r.id === rule.id ? { ...r, is_active: !r.is_active } : r))
      );
    } catch {
      notify('Failed to toggle rule', { type: 'error' });
    }
  };

  const handleDelete = async (ruleId: string) => {
    try {
      const res = await fetch(`${apiBase}/auto-action-rules/${ruleId}`, { method: 'DELETE' });
      if (res.status !== 204) throw new Error('Delete failed');
      setRules((prev) => prev.filter((r) => r.id !== ruleId));
      notify('Rule deleted', { type: 'success' });
    } catch {
      notify('Failed to delete rule', { type: 'error' });
    } finally {
      setConfirmDelete(null);
    }
  };

  return (
    <Box sx={{ p: 3 }}>
      <Title title="Auto-Action Rules" />
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h5" fontWeight={700}>Auto-Action Rules</Typography>
        <Button
          variant="contained"
          startIcon={<AddIcon />}
          onClick={() => navigate('/auto-action-rules/new')}
        >
          Create Rule
        </Button>
      </Box>

      {loading && (
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
          <CircularProgress />
        </Box>
      )}

      {!loading && rules.length === 0 && (
        <Paper
          variant="outlined"
          sx={{ p: 6, textAlign: 'center', borderStyle: 'dashed' }}
        >
          <Typography variant="body1" color="text.secondary" gutterBottom>
            No rules yet.
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            Create your first auto-action rule to automatically book or reject incoming trades.
          </Typography>
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => navigate('/auto-action-rules/new')}
          >
            Create Rule
          </Button>
        </Paper>
      )}

      {!loading && rules.length > 0 && (
        <Paper variant="outlined">
          <Table size="small">
            <TableHead>
              <TableRow sx={{ bgcolor: 'grey.50' }}>
                <TableCell sx={{ fontWeight: 700 }}>Priority</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Name</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Action</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Active</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Expression</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Created</TableCell>
                <TableCell sx={{ fontWeight: 700 }} align="right">Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {rules.map((rule) => (
                <TableRow key={rule.id} sx={{ opacity: rule.is_active ? 1 : 0.5 }} hover>
                  <TableCell>
                    <Typography fontFamily="monospace" fontWeight={700} variant="body2">
                      {rule.priority}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    <Typography fontWeight={600} variant="body2">{rule.name}</Typography>
                    {rule.description && (
                      <Typography variant="caption" color="text.secondary">
                        {rule.description}
                      </Typography>
                    )}
                  </TableCell>
                  <TableCell>
                    <Chip
                      label={rule.action === 'book' ? 'Book' : 'Reject'}
                      color={ACTION_CHIP_COLOR(rule.action)}
                      size="small"
                      variant="outlined"
                    />
                  </TableCell>
                  <TableCell>
                    <Tooltip title="Toggle active/inactive">
                      <Switch
                        size="small"
                        checked={rule.is_active}
                        onChange={() => handleToggleActive(rule)}
                      />
                    </Tooltip>
                  </TableCell>
                  <TableCell>
                    <Typography
                      component="code"
                      variant="caption"
                      sx={{
                        fontFamily: 'monospace',
                        bgcolor: 'action.hover',
                        px: 1,
                        py: 0.5,
                        borderRadius: 1,
                        display: 'block',
                        maxWidth: 300,
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap',
                      }}
                      title={rule.expression}
                    >
                      {rule.expression}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    <Typography variant="caption" color="text.secondary">
                      {new Date(rule.created_at).toLocaleDateString()}
                    </Typography>
                  </TableCell>
                  <TableCell align="right">
                    <Tooltip title="Edit">
                      <IconButton
                        size="small"
                        onClick={() => navigate(`/auto-action-rules/${rule.id}/edit`)}
                      >
                        <EditIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Delete">
                      <IconButton
                        size="small"
                        color="error"
                        onClick={() => setConfirmDelete(rule.id)}
                      >
                        <DeleteIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Paper>
      )}

      <Dialog open={Boolean(confirmDelete)} onClose={() => setConfirmDelete(null)}>
        <DialogTitle>Delete Rule?</DialogTitle>
        <DialogContent>
          <DialogContentText>
            This will permanently delete the rule. Existing audit log entries will be preserved
            with a null rule reference.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmDelete(null)}>Cancel</Button>
          <Button
            color="error"
            variant="contained"
            onClick={() => confirmDelete && handleDelete(confirmDelete)}
          >
            Delete
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
