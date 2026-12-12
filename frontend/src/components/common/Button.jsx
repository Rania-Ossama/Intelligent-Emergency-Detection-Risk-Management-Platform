import Icon from './Icon';
export default function Button({ children, icon, variant = '', className = '', ...props }) {
  return <button type="button" className={`btn ${variant} ${className}`} {...props}>{icon && <Icon name={icon} size={18} />}{children}</button>;
}
