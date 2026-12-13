import '@fontsource/prompt/400.css';
import '@fontsource/prompt/500.css';
import '@fontsource/prompt/600.css';
import '@fontsource/prompt/700.css';
import '$lib/styles/tokens.css';
import '$lib/styles/app.css';
import { mount } from 'svelte';
import App from '$lib/app/App.svelte';
import { initTheme } from '$lib/stores/theme.svelte';

initTheme();
mount(App, { target: document.getElementById('app')! });
