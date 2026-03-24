import ReactFlow, { Background, Controls } from 'reactflow';
import 'reactflow/dist/style.css';

const nodes = [
  {
    id: 'order',
    position: { x: 0, y: 80 },
    data: { label: 'Sales Order' },
  },
  {
    id: 'delivery',
    position: { x: 220, y: 80 },
    data: { label: 'Delivery' },
  },
  {
    id: 'billing',
    position: { x: 440, y: 80 },
    data: { label: 'Billing' },
  },
  {
    id: 'clearing',
    position: { x: 660, y: 80 },
    data: { label: 'Clearing' },
  },
];

const edges = [
  { id: 'e1-2', source: 'order', target: 'delivery' },
  { id: 'e2-3', source: 'delivery', target: 'billing' },
  { id: 'e3-4', source: 'billing', target: 'clearing' },
];

function SampleGraphPanel() {
  return (
    <div className="graph-canvas">
      <ReactFlow nodes={nodes} edges={edges} fitView>
        <Background />
        <Controls />
      </ReactFlow>
    </div>
  );
}

export default SampleGraphPanel;
