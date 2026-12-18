'use client'

import { useRef, useEffect } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { Html } from '@react-three/drei'

interface NeuralOrbProps {
  state: 'idle' | 'listening' | 'thinking' | 'speaking'
}

// Custom shaders for the pearl/silver effect
const vertexShader = `
  varying vec2 vUv;
  varying vec3 vNormal;
  varying vec3 vWorldPosition;
  
  void main() {
    vUv = uv;
    vNormal = normalize(normalMatrix * normal);
    vWorldPosition = (modelMatrix * vec4(position, 1.0)).xyz;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`

const fragmentShader = `
  uniform float uTime;
  uniform float uIntensity;
  uniform vec3 uColorA;
  uniform vec3 uColorB;
  uniform vec3 uColorC;
  uniform float uPulse;
  uniform float uNoiseScale;
  
  varying vec2 vUv;
  varying vec3 vNormal;
  varying vec3 vWorldPosition;
  
  // Simplex 3D noise
  vec3 mod289(vec3 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
  vec4 mod289(vec4 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
  vec4 permute(vec4 x) { return mod289(((x * 34.0) + 1.0) * x); }
  vec4 taylorInvSqrt(vec4 r) { return 1.79284291400159 - 0.85373472095314 * r; }
  
  float snoise(vec3 v) {
    const vec2 C = vec2(1.0/6.0, 1.0/3.0);
    const vec4 D = vec4(0.0, 0.5, 1.0, 2.0);
    
    vec3 i  = floor(v + dot(v, C.yyy));
    vec3 x0 = v - i + dot(i, C.xxx);
    
    vec3 g = step(x0.yzx, x0.xyz);
    vec3 l = 1.0 - g;
    vec3 i1 = min(g.xyz, l.zxy);
    vec3 i2 = max(g.xyz, l.zxy);
    
    vec3 x1 = x0 - i1 + C.xxx;
    vec3 x2 = x0 - i2 + C.yyy;
    vec3 x3 = x0 - D.yyy;
    
    i = mod289(i);
    vec4 p = permute(permute(permute(
      i.z + vec4(0.0, i1.z, i2.z, 1.0))
      + i.y + vec4(0.0, i1.y, i2.y, 1.0))
      + i.x + vec4(0.0, i1.x, i2.x, 1.0));
      
    float n_ = 1.0/7.0;
    vec3 ns = n_ * D.wyz - D.xzx;
    
    vec4 j = p - 49.0 * floor(p * ns.z * ns.z);
    
    vec4 x_ = floor(j * ns.z);
    vec4 y_ = floor(j - 7.0 * x_);
    
    vec4 x = x_ * ns.x + ns.yyyy;
    vec4 y = y_ * ns.x + ns.yyyy;
    vec4 h = 1.0 - abs(x) - abs(y);
    
    vec4 b0 = vec4(x.xy, y.xy);
    vec4 b1 = vec4(x.zw, y.zw);
    
    vec4 s0 = floor(b0) * 2.0 + 1.0;
    vec4 s1 = floor(b1) * 2.0 + 1.0;
    vec4 sh = -step(h, vec4(0.0));
    
    vec4 a0 = b0.xzyw + s0.xzyw * sh.xxyy;
    vec4 a1 = b1.xzyw + s1.xzyw * sh.zzww;
    
    vec3 p0 = vec3(a0.xy, h.x);
    vec3 p1 = vec3(a0.zw, h.y);
    vec3 p2 = vec3(a1.xy, h.z);
    vec3 p3 = vec3(a1.zw, h.w);
    
    vec4 norm = taylorInvSqrt(vec4(dot(p0,p0), dot(p1,p1), dot(p2,p2), dot(p3,p3)));
    p0 *= norm.x; p1 *= norm.y; p2 *= norm.z; p3 *= norm.w;
    
    vec4 m = max(0.6 - vec4(dot(x0,x0), dot(x1,x1), dot(x2,x2), dot(x3,x3)), 0.0);
    m = m * m;
    return 42.0 * dot(m*m, vec4(dot(p0,x0), dot(p1,x1), dot(p2,x2), dot(p3,x3)));
  }
  
  // FBM noise
  float fbm(vec3 p) {
    float value = 0.0;
    float amplitude = 0.5;
    for (int i = 0; i < 5; i++) {
      value += amplitude * snoise(p);
      p *= 2.0;
      amplitude *= 0.5;
    }
    return value;
  }
  
  void main() {
    // Base pearl color
    vec3 baseColor = mix(uColorA, uColorB, 0.5);
    
    // Noise for organic movement
    float noise = fbm(vWorldPosition * uNoiseScale + uTime * 0.3);
    float noise2 = fbm(vWorldPosition * uNoiseScale * 2.0 - uTime * 0.2);
    
    // Fresnel effect for pearl-like rim lighting
    float fresnel = pow(1.0 - abs(dot(vNormal, normalize(vWorldPosition))), 3.0);
    
    // Pulse animation
    float pulse = sin(uTime * 3.0 + noise * 5.0) * 0.5 + 0.5;
    pulse = pow(pulse, 2.0) * uPulse;
    
    // State-based color mixing
    vec3 color = baseColor;
    color = mix(color, uColorC, noise * 0.3 * uIntensity);
    color = mix(color, uColorB, fresnel * 0.8);
    color = mix(color, uColorA, pulse * 0.4 * uIntensity);
    
    // Add subtle iridescence
    float iridescence = sin(vUv.x * 20.0 + uTime) * sin(vUv.y * 20.0 - uTime) * 0.02;
    color += vec3(iridescence) * uIntensity;
    
    // Alpha for glow effect
    float alpha = 0.6 + fresnel * 0.4 + pulse * 0.3;
    alpha *= uIntensity;
    
    gl_FragColor = vec4(color, alpha);
  }
`

// State configurations
const STATE_CONFIGS = {
  idle: {
    colorA: new THREE.Color(0x707090),   // Dark silver
    colorB: new THREE.Color(0xb8b8d0),   // Medium silver
    colorC: new THREE.Color(0x9090a8),   // Silver-blue
    intensity: 0.6,
    pulse: 0.3,
    noiseScale: 0.8,
    rotationSpeed: 0.02,
    scale: 1.0,
  },
  listening: {
    colorA: new THREE.Color(0x8888a8),   // Brighter silver
    colorB: new THREE.Color(0xd0d0e8),   // Bright pearl
    colorC: new THREE.Color(0xa0a0c8),   // Pearl-blue
    intensity: 1.0,
    pulse: 1.0,
    noiseScale: 1.2,
    rotationSpeed: 0.05,
    scale: 1.15,
  },
  thinking: {
    colorA: new THREE.Color(0x7080a0),   // Silver-blue
    colorB: new THREE.Color(0xa0b0d0),   // Cool silver
    colorC: new THREE.Color(0x8898b8),   // Muted blue-silver
    intensity: 0.8,
    pulse: 0.6,
    noiseScale: 1.5,
    rotationSpeed: 0.08,
    scale: 1.05,
  },
  speaking: {
    colorA: new THREE.Color(0x9080a0),   // Warm silver
    colorB: new THREE.Color(0xd8c8e8),   // Warm pearl
    colorC: new THREE.Color(0xb8a8d0),   // Lavender-silver
    intensity: 1.2,
    pulse: 1.5,
    noiseScale: 1.0,
    rotationSpeed: 0.04,
    scale: 1.2,
  },
} as const

function OrbInner({ state }: { state: NeuralOrbProps['state'] }) {
  const meshRef = useRef<THREE.Mesh<THREE.SphereGeometry, THREE.ShaderMaterial>>(null!)
  const materialRef = useRef<THREE.ShaderMaterial>(null!)
  const config = STATE_CONFIGS[state]
  
  // Smooth transitions between states
  useFrame((_, delta) => {
    if (!meshRef.current || !materialRef.current) return
    
    const mat = materialRef.current
    const targetConfig = config
    
    // Lerp uniforms
    mat.uniforms.uIntensity.value = THREE.MathUtils.lerp(
      mat.uniforms.uIntensity.value,
      targetConfig.intensity,
      0.08
    )
    mat.uniforms.uPulse.value = THREE.MathUtils.lerp(
      mat.uniforms.uPulse.value,
      targetConfig.pulse,
      0.1
    )
    mat.uniforms.uNoiseScale.value = THREE.MathUtils.lerp(
      mat.uniforms.uNoiseScale.value,
      targetConfig.noiseScale,
      0.05
    )
    mat.uniforms.uColorA.value.lerp(targetConfig.colorA, 0.08)
    mat.uniforms.uColorB.value.lerp(targetConfig.colorB, 0.08)
    mat.uniforms.uColorC.value.lerp(targetConfig.colorC, 0.08)
    
    // Rotate and pulse
    meshRef.current.rotation.y += targetConfig.rotationSpeed * delta * 60
    meshRef.current.rotation.x += targetConfig.rotationSpeed * 0.5 * delta * 60
    
    const scale = THREE.MathUtils.lerp(
      meshRef.current.scale.x,
      targetConfig.scale,
      0.08
    )
    meshRef.current.scale.setScalar(scale)
  })
  
  // Update time uniform
  useFrame(() => {
    if (materialRef.current) {
      materialRef.current.uniforms.uTime.value = performance.now() * 0.001
    }
  })
  
  return (
    <mesh ref={meshRef} renderOrder={1}>
      <sphereGeometry args={[1, 128, 128]} />
      <shaderMaterial
        ref={materialRef}
        vertexShader={vertexShader}
        fragmentShader={fragmentShader}
        uniforms={{
          uTime: { value: 0 },
          uIntensity: { value: config.intensity },
          uPulse: { value: config.pulse },
          uNoiseScale: { value: config.noiseScale },
          uColorA: { value: config.colorA },
          uColorB: { value: config.colorB },
          uColorC: { value: config.colorC },
        }}
        transparent
        depthWrite={false}
        side={THREE.DoubleSide}
      />
    </mesh>
  )
}

function OrbGlow({ state }: { state: NeuralOrbProps['state'] }) {
  const meshRef = useRef<THREE.Mesh<THREE.SphereGeometry, THREE.MeshBasicMaterial>>(null!)
  const config = STATE_CONFIGS[state]
  
  useFrame((_, delta) => {
    if (!meshRef.current) return
    meshRef.current.rotation.y += config.rotationSpeed * 0.3 * delta * 60
    meshRef.current.rotation.x -= config.rotationSpeed * 0.2 * delta * 60
    
    const pulse = Math.sin(performance.now() * 0.002) * 0.1 + 0.9
    meshRef.current.scale.setScalar(config.scale * pulse * 1.4)
    const material = meshRef.current.material as THREE.MeshBasicMaterial
    material.opacity = config.intensity * 0.15 * pulse
  })
  
  return (
    <mesh ref={meshRef} renderOrder={0}>
      <sphereGeometry args={[1, 64, 64]} />
      <meshBasicMaterial
        color={config.colorB}
        transparent
        opacity={config.intensity * 0.15}
        depthWrite={false}
        side={THREE.BackSide}
        blending={THREE.AdditiveBlending}
      />
    </mesh>
  )
}

function Particles({ state }: { state: NeuralOrbProps['state'] }) {
  const pointsRef = useRef<THREE.Points<THREE.BufferGeometry, THREE.PointsMaterial>>(null!)
  const config = STATE_CONFIGS[state]
  const positionsRef = useRef<Float32Array>()
  const sizesRef = useRef<Float32Array>()
  const colorsRef = useRef<Float32Array>()
  
  useEffect(() => {
    if (!pointsRef.current) return
    
    const count = 800
    positionsRef.current = new Float32Array(count * 3)
    sizesRef.current = new Float32Array(count)
    colorsRef.current = new Float32Array(count * 3)
    
    for (let i = 0; i < count; i++) {
      // Spherical distribution
      const radius = 1.2 + Math.random() * 0.8
      const theta = Math.random() * Math.PI * 2
      const phi = Math.acos(2 * Math.random() - 1)
      
      positionsRef.current[i * 3] = radius * Math.sin(phi) * Math.cos(theta)
      positionsRef.current[i * 3 + 1] = radius * Math.sin(phi) * Math.sin(theta)
      positionsRef.current[i * 3 + 2] = radius * Math.cos(phi)
      
      sizesRef.current[i] = Math.random() * 2 + 0.5
      
      // Color variation
      const color = config.colorB.clone().lerp(config.colorC, Math.random())
      colorsRef.current[i * 3] = color.r
      colorsRef.current[i * 3 + 1] = color.g
      colorsRef.current[i * 3 + 2] = color.b
    }
    
    const geometry = pointsRef.current.geometry
    geometry.setAttribute('position', new THREE.BufferAttribute(positionsRef.current, 3))
    geometry.setAttribute('size', new THREE.BufferAttribute(sizesRef.current, 1))
    geometry.setAttribute('color', new THREE.BufferAttribute(colorsRef.current, 3))
    geometry.attributes.position.needsUpdate = true
    geometry.attributes.size.needsUpdate = true
    geometry.attributes.color.needsUpdate = true
  }, [state])
  
  useFrame((_, delta) => {
    if (!pointsRef.current || !positionsRef.current) return
    
    const positions = pointsRef.current.geometry.attributes.position.array as Float32Array
    const time = performance.now() * 0.001
    
    for (let i = 0; i < positions.length; i += 3) {
      // Gentle orbital motion
      const x = positions[i]
      const z = positions[i + 2]
      
      positions[i] = x * Math.cos(config.rotationSpeed * delta * 30) - z * Math.sin(config.rotationSpeed * delta * 30)
      positions[i + 2] = x * Math.sin(config.rotationSpeed * delta * 30) + z * Math.cos(config.rotationSpeed * delta * 30)
      positions[i + 1] += Math.sin(time + i * 0.01) * 0.001
    }
    
    pointsRef.current.geometry.attributes.position.needsUpdate = true
    pointsRef.current.rotation.y += config.rotationSpeed * 0.1 * delta * 60
    const material = pointsRef.current.material as THREE.PointsMaterial
    material.opacity = config.intensity * 0.4
    material.size = config.scale * 1.5
  })
  
  return (
    <points ref={pointsRef} renderOrder={2}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" count={800} itemSize={3} />
        <bufferAttribute attach="attributes-size" count={800} itemSize={1} />
        <bufferAttribute attach="attributes-color" count={800} itemSize={3} />
      </bufferGeometry>
      <pointsMaterial
        size={2}
        sizeAttenuation
        transparent
        opacity={0.4}
        vertexColors
        blending={THREE.AdditiveBlending}
        depthWrite={false}
      />
    </points>
  )
}

function Ring({ state }: { state: NeuralOrbProps['state'] }) {
  const meshRef = useRef<THREE.Mesh<THREE.RingGeometry, THREE.MeshBasicMaterial>>(null!)
  const config = STATE_CONFIGS[state]
  
  useFrame((_, delta) => {
    if (!meshRef.current) return
    meshRef.current.rotation.z += config.rotationSpeed * delta * 60
    meshRef.current.rotation.x += config.rotationSpeed * 0.3 * delta * 60
    
    const pulse = Math.sin(performance.now() * 0.003) * 0.1 + 0.9
    meshRef.current.scale.setScalar(config.scale * pulse * 1.8)
    const material = meshRef.current.material as THREE.MeshBasicMaterial
    material.opacity = config.intensity * 0.1 * pulse
  })
  
  return (
    <mesh ref={meshRef} renderOrder={0}>
      <ringGeometry args={[1.6, 1.8, 64, 1, 0, Math.PI * 2]} />
      <meshBasicMaterial
        color={config.colorB}
        transparent
        opacity={config.intensity * 0.1}
        side={THREE.DoubleSide}
        blending={THREE.AdditiveBlending}
        depthWrite={false}
      />
    </mesh>
  )
}

export function NeuralOrb({ state }: NeuralOrbProps) {
  const currentConfig = STATE_CONFIGS[state]
  
  return (
    <div className="orb-container">
      <Canvas
        camera={{ position: [0, 0, 4], fov: 35 }}
        gl={{ 
          antialias: true, 
          alpha: true, 
          preserveDrawingBuffer: true,
          powerPreference: 'high-performance',
        }}
        style={{ width: '100%', height: '100%', display: 'block' }}
      >
        <color attach="background" args={['#0a0a0f']} />
        <fog attach="fog" args={['#0a0a0f', 2, 10]} />
        
        {/* Lights for pearl effect */}
        <ambientLight intensity={0.3} color="#e8e8f0" />
        <directionalLight position={[2, 3, 2]} intensity={0.5} color="#ffffff" />
        <directionalLight position={[-2, -1, 1]} intensity={0.3} color="#b8b8d0" />
        <hemisphereLight intensity={0.4} groundColor="#1a1a24" color="#e8e8f0" />
        
        {/* Orb components - layered for depth */}
        <Ring state={state} />
        <OrbGlow state={state} />
        <OrbInner state={state} />
        <Particles state={state} />
        
        {/* Center label */}
        <Html
          position={[0, 0, 0]}
          center
          fullscreen
          zIndexRange={[100, 100]}
        >
          <div className="orb-label">
            <span className="orb-name">ALFRED</span>
            <span className="orb-version">v0.1</span>
          </div>
        </Html>
      </Canvas>
      
      {/* CSS glow overlay for extra shine */}
      <div className="css-glow" style={{
        background: `radial-gradient(ellipse at center, ${currentConfig.colorB.getStyle()} 0%, transparent 70%)`,
        opacity: currentConfig.intensity * 0.15,
      }} />
    </div>
  )
}