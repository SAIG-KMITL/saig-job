import './lib/tokens.css';
import './app.css';
import { mount } from 'svelte';
import App from './App.svelte';
import { initTheme } from './lib/stores/theme.svelte';

initTheme();
mount(App, { target: document.getElementById('app')! });
