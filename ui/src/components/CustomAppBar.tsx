import React from 'react';
import { AppBar } from 'react-admin';
import {
  IconButton,
  Menu,
  MenuItem,
  ListItemIcon,
  ListItemText,
  Tooltip,
} from '@mui/material';
import SettingsIcon from '@mui/icons-material/Settings';
import FlashOnIcon from '@mui/icons-material/FlashOn';
import { useNavigate } from 'react-router-dom';

const SettingsButton: React.FC = () => {
  const [anchor, setAnchor] = React.useState<null | HTMLElement>(null);
  const navigate = useNavigate();

  return (
    <>
      <Tooltip title="Settings">
        <IconButton
          color="inherit"
          onClick={(e) => setAnchor(e.currentTarget)}
          size="large"
          aria-label="open settings menu"
        >
          <SettingsIcon />
        </IconButton>
      </Tooltip>
      <Menu
        anchorEl={anchor}
        open={Boolean(anchor)}
        onClose={() => setAnchor(null)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        transformOrigin={{ vertical: 'top', horizontal: 'right' }}
      >
        <MenuItem
          onClick={() => {
            navigate('/auto-action-rules');
            setAnchor(null);
          }}
        >
          <ListItemIcon>
            <FlashOnIcon fontSize="small" />
          </ListItemIcon>
          <ListItemText>Auto-Action Rules</ListItemText>
        </MenuItem>
      </Menu>
    </>
  );
};

export const CustomAppBar = () => <AppBar toolbar={<SettingsButton />} />;
