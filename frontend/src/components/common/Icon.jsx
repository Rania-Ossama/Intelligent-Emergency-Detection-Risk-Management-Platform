import { icons } from '../../constants/artwork';

// The paths are fixed, trusted SVG assets copied from the prototype.
export default function Icon({ name, size = 24 }) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" dangerouslySetInnerHTML={{ __html: icons[name] || icons.cross }} />;
}
