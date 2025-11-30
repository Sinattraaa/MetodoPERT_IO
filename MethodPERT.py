import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from collections import defaultdict, deque

class PERT:
    def __init__(self):
        self.tareas = {}
        self.grafo = defaultdict(list)  # {tarea: [sucesoras]}
        self.predecesoras = defaultdict(list)  # {tarea: [predecesoras]}
        
    def agregar_tarea(self, nombre, duracion_optimista, duracion_probable, duracion_pesimista, predecesoras=[]):
        """
        Agrega una tarea al proyecto PERT
        
        Args:
            nombre: Identificador de la tarea
            duracion_optimista: Mejor caso (a)
            duracion_probable: Caso más probable (m)
            duracion_pesimista: Peor caso (b)
            predecesoras: Lista de tareas que deben completarse antes
        """
        # Calcular tiempo esperado: TE = (a + 4m + b) / 6
        te = (duracion_optimista + 4 * duracion_probable + duracion_pesimista) / 6
        
        # Calcular varianza: σ² = [(b - a) / 6]²
        varianza = ((duracion_pesimista - duracion_optimista) / 6) ** 2
        
        self.tareas[nombre] = {
            'optimista': duracion_optimista,
            'probable': duracion_probable,
            'pesimista': duracion_pesimista,
            'te': te,
            'varianza': varianza,
            'predecesoras': predecesoras[:],
            'ES': 0,  # Early Start
            'EF': 0,  # Early Finish
            'LS': 0,  # Late Start
            'LF': 0,  # Late Finish
            'holgura': 0
        }
        
        # Construir grafo de dependencias
        self.predecesoras[nombre] = predecesoras[:]
        for pred in predecesoras:
            self.grafo[pred].append(nombre)
    
    def orden_topologico(self):
        """Retorna un ordenamiento topológico de las tareas"""
        grados_entrada = {tarea: len(preds) for tarea, preds in self.predecesoras.items()}
        
        # Agregar tareas sin predecesoras
        for tarea in self.tareas:
            if tarea not in grados_entrada:
                grados_entrada[tarea] = 0
        
        cola = deque([t for t in self.tareas if grados_entrada[t] == 0])
        resultado = []
        
        while cola:
            tarea = cola.popleft()
            resultado.append(tarea)
            
            for sucesora in self.grafo[tarea]:
                grados_entrada[sucesora] -= 1
                if grados_entrada[sucesora] == 0:
                    cola.append(sucesora)
        
        return resultado
    
    def calcular_tiempos_tempranos(self):
        """Calcula ES (Early Start) y EF (Early Finish) para cada tarea"""
        orden = self.orden_topologico()
        
        for tarea in orden:
            if not self.tareas[tarea]['predecesoras']:
                self.tareas[tarea]['ES'] = 0
            else:
                self.tareas[tarea]['ES'] = max(
                    self.tareas[pred]['EF'] 
                    for pred in self.tareas[tarea]['predecesoras']
                )
            
            self.tareas[tarea]['EF'] = self.tareas[tarea]['ES'] + self.tareas[tarea]['te']
    
    def calcular_tiempos_tardios(self):
        """Calcula LS (Late Start) y LF (Late Finish) para cada tarea"""
        orden = list(reversed(self.orden_topologico()))
        
        for tarea in orden:
            sucesoras = self.grafo[tarea]
            
            if not sucesoras:
                self.tareas[tarea]['LF'] = self.tareas[tarea]['EF']
            else:
                self.tareas[tarea]['LF'] = min(
                    self.tareas[suc]['LS'] 
                    for suc in sucesoras
                )
            
            self.tareas[tarea]['LS'] = self.tareas[tarea]['LF'] - self.tareas[tarea]['te']
            self.tareas[tarea]['holgura'] = self.tareas[tarea]['LS'] - self.tareas[tarea]['ES']
    
    def encontrar_ruta_critica(self):
        """Identifica las tareas en la ruta crítica (holgura = 0)"""
        return [tarea for tarea, info in self.tareas.items() if abs(info['holgura']) < 0.01]
    
    def calcular(self):
        """Ejecuta todos los cálculos PERT"""
        self.calcular_tiempos_tempranos()
        self.calcular_tiempos_tardios()
        return self.encontrar_ruta_critica()
    
    def graficar(self):
        """Genera el gráfico de red PERT"""
        fig, ax = plt.subplots(figsize=(16, 10), facecolor='#1a1a2e')
        ax.set_facecolor('#1a1a2e')  # Azul oscuro
        
        # Identificar ruta crítica
        ruta_critica = self.encontrar_ruta_critica()
        
        # Calcular posiciones de los nodos (layout simple por niveles)
        niveles = self._calcular_niveles()
        posiciones = self._calcular_posiciones(niveles)
        
        # Dibujar conexiones (aristas)
        for tarea_origen in self.grafo:
            for tarea_destino in self.grafo[tarea_origen]:
                x1, y1 = posiciones[tarea_origen]
                x2, y2 = posiciones[tarea_destino]
                
                # Determinar color y grosor
                if tarea_origen in ruta_critica and tarea_destino in ruta_critica:
                    color = '#00ff00'  # Verde brillante para mejor ruta
                    linewidth = 4
                    alpha = 1.0
                else:
                    color = 'gray'
                    linewidth = 2
                    alpha = 0.6
                
                # Dibujar flecha
                ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                           arrowprops=dict(arrowstyle='->', lw=linewidth, 
                                         color=color, alpha=alpha))
                
                # Etiqueta de duración
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                te = self.tareas[tarea_destino]['te']
                ax.text(mx, my + 0.15, f'{te:.1f}', 
                       fontsize=10, ha='center', fontweight='bold',
                       bbox=dict(boxstyle='round,pad=0.4', facecolor='#2d2d44', 
                                edgecolor='#00ff00' if (tarea_origen in ruta_critica and tarea_destino in ruta_critica) else '#6c757d', 
                                alpha=0.95, linewidth=2),
                       color='white')
        
        # Dibujar nodos (asegurar que todos se dibujen)
        for tarea in self.tareas.keys():
            if tarea not in posiciones:
                continue
                
            x, y = posiciones[tarea]
            
            if tarea in ruta_critica:
                color = '#00ff00'  # Verde brillante para mejor ruta
                edge_color = '#00cc00'
            else:
                color = '#3d5a80'  # Azul grisáceo
                edge_color = '#293241'
            
            # Círculo del nodo
            circle = plt.Circle((x, y), 0.4, color=color, ec=edge_color, 
                               linewidth=4, zorder=10, alpha=0.95)
            ax.add_patch(circle)
            
            # Nombre de la tarea
            ax.text(x, y, tarea, fontsize=16, fontweight='bold', 
                   ha='center', va='center', zorder=11, color='white')
            
            # Información adicional (ES/EF)
            info = self.tareas[tarea]
            ax.text(x, y - 0.65, f"ES:{info['ES']:.1f} EF:{info['EF']:.1f}", 
                   fontsize=9, ha='center', style='italic', 
                   bbox=dict(boxstyle='round,pad=0.4', facecolor='#2d2d44', 
                            edgecolor=edge_color, alpha=0.9, linewidth=2),
                   color='white')
        
        # Leyenda
        critica_patch = mpatches.Patch(color='#00ff00', label='✓ MEJOR RUTA (Crítica)')
        normal_patch = mpatches.Patch(color='#3d5a80', label='Tarea Normal')
        legend = ax.legend(handles=[critica_patch, normal_patch], loc='upper right', 
                          fontsize=12, facecolor='#2d2d44', edgecolor='white', 
                          framealpha=0.95, labelcolor='white')
        
        # Configuración del gráfico
        all_x = [x for x, y in posiciones.values()]
        all_y = [y for x, y in posiciones.values()]
        
        margin = 2
        ax.set_xlim(min(all_x) - margin, max(all_x) + margin)
        ax.set_ylim(min(all_y) - margin, max(all_y) + margin)
        ax.set_aspect('equal')
        ax.axis('off')
        
        plt.title('Diagrama PERT - Optimización de Tareas\n✅ LA MEJOR RUTA ESTÁ EN VERDE', 
                 fontsize=18, fontweight='bold', pad=20, color='#00ff00')
        plt.tight_layout()
        plt.show()
    
    def _calcular_niveles(self):
        """Calcula el nivel de cada tarea para el layout"""
        niveles = {}
        orden = self.orden_topologico()
        
        for tarea in orden:
            if not self.tareas[tarea]['predecesoras']:
                niveles[tarea] = 0
            else:
                niveles[tarea] = max(niveles[pred] for pred in self.tareas[tarea]['predecesoras']) + 1
        
        return niveles
    
    def _calcular_posiciones(self, niveles):
        """Calcula las posiciones (x, y) de cada nodo"""
        posiciones = {}
        tareas_por_nivel = defaultdict(list)
        
        # Agrupar tareas por nivel
        for tarea, nivel in niveles.items():
            tareas_por_nivel[nivel].append(tarea)
        
        # Calcular posiciones para cada nivel
        for nivel, tareas in tareas_por_nivel.items():
            num_tareas = len(tareas)
            tareas_ordenadas = sorted(tareas)
            
            # Centrar verticalmente las tareas del nivel
            if num_tareas == 1:
                y_start = 0
            else:
                y_start = (num_tareas - 1) * 2
            
            for i, tarea in enumerate(tareas_ordenadas):
                x = nivel * 4
                y = y_start - i * 4
                posiciones[tarea] = (x, y)
        
        return posiciones
    
    def obtener_secuencia_ruta_critica(self):
        """Obtiene la secuencia ordenada de la ruta crítica"""
        ruta_critica = set(self.encontrar_ruta_critica())
        
        # Encontrar la tarea inicial (sin predecesoras en la ruta crítica)
        inicio = None
        for tarea in ruta_critica:
            preds_criticas = [p for p in self.tareas[tarea]['predecesoras'] if p in ruta_critica]
            if not preds_criticas:
                inicio = tarea
                break
        
        if not inicio:
            return sorted(ruta_critica)
        
        # Construir secuencia siguiendo las conexiones
        secuencia = [inicio]
        actual = inicio
        
        while True:
            # Buscar siguiente tarea en ruta crítica
            siguiente = None
            for candidato in self.grafo[actual]:
                if candidato in ruta_critica and candidato not in secuencia:
                    siguiente = candidato
                    break
            
            if not siguiente:
                break
            
            secuencia.append(siguiente)
            actual = siguiente
        
        return secuencia
    
    def mostrar_resultados(self):
        """Muestra tabla con resultados del análisis PERT"""
        print("\n" + "="*105)
        print("RESULTADOS DEL ANÁLISIS PERT")
        print("="*105)
        print(f"{'Tarea':<8} {'TE':<8} {'ES':<8} {'EF':<8} {'LS':<8} {'LF':<8} {'Holgura':<10} {'Crítica':<10}")
        print("-"*105)
        
        for tarea, info in sorted(self.tareas.items()):
            es_critica = "SÍ" if abs(info['holgura']) < 0.01 else "NO"
            print(f"{tarea:<8} {info['te']:<8.2f} {info['ES']:<8.2f} {info['EF']:<8.2f} "
                  f"{info['LS']:<8.2f} {info['LF']:<8.2f} {info['holgura']:<10.2f} {es_critica:<10}")
        
        print("-"*105)
        
        # Información de la mejor ruta (ruta crítica)
        secuencia_critica = self.obtener_secuencia_ruta_critica()
        duracion_proyecto = max(info['EF'] for info in self.tareas.values())
        varianza_total = sum(self.tareas[t]['varianza'] for t in secuencia_critica)
        desviacion = varianza_total**0.5
        
        print("\n" + "🎯 " + "="*100)
        print("                           MEJOR RUTA (RUTA CRÍTICA)")
        print("="*105)
        
        print(f"\n📍 SECUENCIA ÓPTIMA: {' → '.join(secuencia_critica)}")
        print(f"\n⏱️  DURACIÓN TOTAL DEL PROYECTO: {duracion_proyecto:.2f} unidades de tiempo")
        print(f"\n⚠️  IMPORTANCIA: Esta es la ruta MÁS LARGA del proyecto.")
        print("   Cualquier retraso en estas tareas retrasará TODO el proyecto.")
        
        print(f"\n📊 ESTADÍSTICAS DE LA RUTA CRÍTICA:")
        print(f"   • Varianza total: {varianza_total:.4f}")
        print(f"   • Desviación estándar: {desviacion:.2f}")
        print(f"   • Número de tareas críticas: {len(secuencia_critica)}")
        
        # Detalles de cada tarea en la ruta crítica
        print(f"\n📋 DESGLOSE DE TAREAS CRÍTICAS:")
        tiempo_acumulado = 0
        for i, tarea in enumerate(secuencia_critica, 1):
            info = self.tareas[tarea]
            tiempo_acumulado += info['te']
            print(f"   {i}. {tarea}: {info['te']:.2f} unidades → Acumulado: {tiempo_acumulado:.2f}")
        
        # Tareas con holgura
        tareas_holgura = [(t, self.tareas[t]['holgura']) for t in self.tareas 
                         if abs(self.tareas[t]['holgura']) > 0.01]
        
        if tareas_holgura:
            print(f"\n✅ TAREAS CON FLEXIBILIDAD (No críticas):")
            for tarea, holgura in sorted(tareas_holgura, key=lambda x: x[1], reverse=True):
                print(f"   • {tarea}: puede retrasarse hasta {holgura:.2f} unidades sin afectar el proyecto")
        
        print("\n" + "="*105 + "\n")


# EJEMPLO DE USO
if __name__ == "__main__":
    # Crear proyecto PERT para producción textil
    proyecto = PERT()
    
    # Actividades del proceso textil
    proyecto.agregar_tarea('A_Diseño', 2, 3, 5, [])
    proyecto.agregar_tarea('B_Compra_Tela', 3, 5, 8, [])
    proyecto.agregar_tarea('C_Compra_Insumos', 2, 3, 4, [])
    proyecto.agregar_tarea('D_Patronaje', 1, 2, 4, ['A_Diseño'])
    proyecto.agregar_tarea('E_Corte', 2, 4, 6, ['B_Compra_Tela', 'D_Patronaje'])
    proyecto.agregar_tarea('F_Estampado', 3, 5, 9, ['A_Diseño', 'E_Corte'])
    proyecto.agregar_tarea('G_Costura', 4, 6, 10, ['E_Corte', 'C_Compra_Insumos'])
    proyecto.agregar_tarea('H_Acabados', 1, 2, 3, ['F_Estampado', 'G_Costura'])
    proyecto.agregar_tarea('I_Control_Calidad', 1, 2, 4, ['H_Acabados'])
    proyecto.agregar_tarea('J_Empaque', 1, 1, 2, ['I_Control_Calidad'])
    
    # Calcular
    proyecto.calcular()
    
    # Mostrar resultados
    proyecto.mostrar_resultados()
    
    # Graficar
    proyecto.graficar()
