import { render } from 'preact'
import { App } from './app'
import './styles/index.css'

const raiz = document.getElementById('app')
if (raiz) render(<App />, raiz)
